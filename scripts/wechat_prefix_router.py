#!/usr/bin/env python3
"""
WeChat 消息前缀路由中间件。
在 Hermes agent 层拦截 @风水/@命理/@酸菜/@风水评估 前缀，自动路由到对应profile处理。

用法（单条路由）：
    python wechat_prefix_router.py "@命理 分析这个八字"
    → 返回 mingli profile 的处理结果

用法（批量测试）：
    python wechat_prefix_router.py --test

路由规则：
    @风水  → fengshui (当前profile, 直接返回message本体)
    @命理  → mingli
    @姓名  → mingli (起名/测名/姓名分析，xingming-xue skill)
    @酸菜  → sauerkraut
    @风水评估  → fs_assess (拍照→通义千问VL→DeepSeek+知识库→报告)

    无前缀 → 返回空(走正常流程)
"""

import subprocess
import sys
import os
import json
import re

PREFIX_MAP = {
    "@风水": "fengshui",   # 当前profile，仅消息转发
    "@命理": "mingli",
    "@姓名": "mingli",     # 姓名学路由到mingli（xingming-xue skill）
    "@酸菜": "sauerkraut",      # sauerkraut 营销
    "@风水评估": "fs_assess",   # 拍照风水评估（图片→视觉识别→报告）
}

# sauerkraut、mingli 等Profile已有完整配置，直接路由即可

# API密钥注入
def load_api_keys():
    """从安全文件+全局.env加载API密钥"""
    keys = {}
    key_files = [
        ("AGNES_API_KEY", "C:/Users/P15/AppData/Local/hermes/agnes.env"),
        ("DEEPSEEK_API_KEY", "C:/Users/P15/AppData/Local/hermes/deepseek.env"),
        ("KIMI_CN_API_KEY", "C:/Users/P15/AppData/Local/hermes/kimi.env"),
    ]
    for env_name, path in key_files:
        try:
            with open(path) as f:
                val = f.read().strip().strip('"').strip("'")
                if val and val != "***":
                    keys[env_name] = val
        except (FileNotFoundError, IOError):
            pass
    # 兜底：从全局 .env 读取缺失的key
    import os
    env_path = os.path.expanduser("~/.hermes/.env")
    try:
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k.endswith("_API_KEY") and k not in keys and v and v != "***":
                        keys[k] = v
    except (FileNotFoundError, IOError):
        pass
    return keys


def route_message(message):
    """
    检查消息前缀，路由到对应profile。
    返回 (profile_name, response_text) 或 (None, None) 表示无前缀。
    """
    message = message.strip()
    if not message:
        return None, None

    # 匹配 @前缀 (先strip前导空格)
    message_stripped = message.lstrip()
    matched_prefix = None
    matched_profile = None
    
    # 按长度降序匹配（避免 @风 匹配 @风水 前先匹配）
    for prefix in sorted(PREFIX_MAP.keys(), key=len, reverse=True):
        if message_stripped.startswith(prefix):
            matched_prefix = prefix
            matched_profile = PREFIX_MAP[prefix]
            break

    if not matched_prefix:
        return None, None

    # 去掉前缀，去掉前导空格
    actual_message = message[len(matched_prefix):].strip()
    
    if not actual_message:
        return matched_profile, f"请输入指令，如 `{matched_prefix} 分析这个八字`"

    # @风水 = 当前profile，直接返回消息本体（走正常agent流程）
    if matched_profile == "fengshui":
        return matched_profile, actual_message

    # @风水评估 = 调用风水评估桥接脚本（需要图片路径）
    if matched_profile == "fs_assess":
        # 返回到 main()，由 call_fs_assessment 处理
        return matched_profile, None

    # 路由到其他profile
    return matched_profile, None  # None = 需要调用hermes CLI


def call_hermes_cli(profile, message, timeout=120):
    """通过 hermes -p <profile> -z <message> 调用对应profile的agent"""
    api_keys = load_api_keys()
    env = os.environ.copy()
    env.update(api_keys)

    cmd = ["hermes", "-p", profile, "-z", message]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=timeout,
            env=env,
            text=True,
        )
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        
        # -z 模式下 stdout 可能为空（流式输出问题）
        if stdout:
            return stdout
        elif stderr:
            # 取 stderr 最后500字作为 fallback
            lines = stderr.split("\n")[-10:]
            return "\n".join(lines)
        else:
            return f"[{profile}] 处理完成，但返回为空。"
    except subprocess.TimeoutExpired:
        return f"[{profile}] 处理超时(>{timeout}s)"
    except FileNotFoundError:
        return f"[{profile}] hermes CLI 不可用"
    except Exception as e:
        return f"[{profile}] 路由错误: {e}"


FS_ASSESS_SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/fs_assess_bridge.py"

def call_fs_assessment(message):
    """调用风水评估桥接脚本
    message 格式: <图片路径> [--room 类型] [--dir 朝向]
    """
    if not message:
        return "🏠 **风水评估**\n用法: @风水评估 <图片路径> [--room 客厅/卧室/厨房/办公室]\n例如: @风水评估 /path/to/photo.jpg --room 客厅"
    
    cmd = ["python3", FS_ASSESS_SCRIPT] + message.split()
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=120, text=True)
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        if stdout:
            return stdout
        elif stderr:
            return f"⚠️ 评估出错:\n{stderr[:500]}"
        else:
            return "⚠️ 评估返回为空，请重试。"
    except subprocess.TimeoutExpired:
        return "⏱️ 评估超时(>120s)，请稍后重试。"
    except FileNotFoundError:
        return "❌ 评估脚本不可用，请联系管理员。"
    except Exception as e:
        return f"❌ 评估错误: {e}"


def main():
    if len(sys.argv) < 2:
        print("用法: python wechat_prefix_router.py \"<消息>\"", file=sys.stderr)
        sys.exit(1)

    if sys.argv[1] == "--test":
        run_tests()
        return

    message = " ".join(sys.argv[1:])
    profile, response = route_message(message)
    
    if profile is None:
        # 无前缀 → 静默退出，让正常流程处理
        print("__NO_ROUTE__", end="")
        return
    
    if response is not None:
        # 直接返回（@风水 或 空消息）
        print(response, end="")
        return
    
    # 需要路由到其他profile
    actual_message = message[len([p for p in PREFIX_MAP.keys() if message.startswith(p)][0]):].strip()
    
    # @风水评估 → 调用风水评估桥接脚本
    if profile == "fs_assess":
        result = call_fs_assessment(actual_message)
    else:
        result = call_hermes_cli(profile, actual_message)
    print(result, end="")


def run_tests():
    """测试所有路由规则"""
    tests = [
        "@命理 分析这个八字：甲子年乙丑月丙寅日丁卯时",
        "@风水评估 看看这个客厅风水怎样",
        "@风水 写一篇大门风水文章",
        "@酸菜 今天采集结果",
        "普通消息不带前缀",
        "@命理",
        "@风水",
        " @命理 带空格前缀",
    ]
    
    for msg in tests:
        profile, response = route_message(msg)
        print(f"输入: {msg}")
        if profile:
            if response is not None:
                print(f"  → 路由: {profile}")
                print(f"  → 响应: {response[:80]}...")
            else:
                # 提取去掉前缀后的消息内容
                s = msg.lstrip()
                for p in sorted(PREFIX_MAP.keys(), key=len, reverse=True):
                    if s.startswith(p):
                        actual = s[len(p):].strip()
                        break
                else:
                    actual = s
                print(f"  → 路由: {profile} (需调用CLI)")
                print(f"  → 消息: {actual[:80]}")
        else:
            print(f"  → 无路由（正常流程）")
        print()


if __name__ == "__main__":
    main()


def call_api_direct(profile, message):
    """直连API，不走hermes CLI"""
    import requests
    ag = open("C:/Users/P15/AppData/Local/hermes/agnes.env").read().split("=",1)[1].strip().strip(chr(34)).strip(chr(39))
    ds = open("C:/Users/P15/AppData/Local/hermes/deepseek.env").read().split("=",1)[1].strip().strip(chr(34)).strip(chr(39))
    
    if profile == "mingli":
        url, model, key = "https://api.deepseek.com/v1/chat/completions", "deepseek-chat", ds
    else:
        url, model, key = "https://apihub.agnes-ai.cn/v1/chat/completions", "agnes-2.5-flash", ag
    
    r = requests.post(url, headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "messages": [{"role":"user","content":message}], "max_tokens": 500}, timeout=30)
    return r.json()["choices"][0]["message"]["content"] if r.status_code == 200 else f"HTTP {r.status_code}"
