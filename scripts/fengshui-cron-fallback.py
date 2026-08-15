#!/usr/bin/env python3
"""
国学风水7平台内容生成 — 带模型fallback的Cron脚本
先试 Agnes-2.0 (通过 Agnes API 直调)，402余额不足时切 deepseek-v4-flash (通过 Hermes CLI)
"""
import os, sys, json, subprocess, re
from pathlib import Path
from datetime import datetime
from openai import OpenAI

today = datetime.now().strftime("%Y-%m-%d")
output_dir = f"E:/课程/国学 内容/{today}"
os.makedirs(output_dir, exist_ok=True)

# ===== 构建系统提示 =====
system_prompt = """你是国学风水内容创作专家。严格遵循以下风格规范：

## 风格要求
- 兰志勇风格：形家风水、师曰体、历史故事开篇、案例穿插，文末不署名
- 口语化接地气（用"啥/门道/讲透"等口语词）
- 引经据典有出处（标注出自哪本书/哪派理论）
- 禁用玄虚营销话术

## 内容要求
- 每篇至少4张配图（开头1+正文2+结尾1），标注[图：描述]
- 风水面：选房、办公桌布局、财位、卧室禁忌、文昌位等

## 禁止
- 不用"赋能/抓手/闭环/众所周知/小编/家人们"
- 禁止"保证发财/逆天改命/治愈/根治"
"""

task_prompt = f"""今天是 {today}。
输出目录: {output_dir}

请生成以下7平台国学风水内容：

1. 抖音脚本（3条，15-50秒/条，含分镜表+即梦Prompt，9:16竖屏）
   - 钩子类型：反常识/冲突/实用技巧
   - 每个镜头：画面描述 + 口播文案 + 即梦AI Prompt

2. 快手脚本（3条，15-60秒/条，含分镜表+即梦Prompt，9:16竖屏）
   - 更接地气、方言感、实用派

3. 小红书种草文案（2条，含标题+正文+标签）
   - 标题15字内+emoji+悬念
   - 正文3段式（痛点→方案→案例）

4. 公众号深度推文（1篇，2000-4000字）
   - 兰志勇体：历史故事/真实案例开篇 → 理论展开 → 配图佐证 → 实用建议
   - 配4张图（开头1+正文2+结尾1）

5. 视频号脚本+配文（1条，30-60秒，16:9横屏）
   - 品质感+人文调性

6. 知乎专业回答（1篇，800-1500字）
   - 理性+专业+五段式分析

7. 头条文章（1篇，1500-2500字，同步公众号改版）
   - 标题更猎奇/数字型

生成本文时直接写出完整内容。"""

def get_agnes_key():
    """读取 Agnes API Key"""
    for src in [os.environ.get("AGNES_API_KEY", "")]:
        if src and src != "***":
            return src
    env_file = os.path.expanduser("~/.hermes/agnes.env")
    if os.path.exists(env_file):
        for line in open(env_file):
            if "AGNES_API_KEY" in line and "=" in line:
                return line.split("=", 1)[1].strip().strip("\"'")
    b64_file = os.path.expanduser("~/.hermes/.agnes_key_b64")
    if os.path.exists(b64_file):
        import base64
        return base64.b64decode(open(b64_file).read().strip()).decode()
    return None

def try_agnes():
    """尝试用 Agnes API 直调生成"""
    api_key = get_agnes_key()
    if not api_key or api_key == "***":
        print("   ⚠️ Agnes key 不可用", flush=True)
        return None
    
    try:
        client = OpenAI(api_key=api_key, base_url="https://apihub.agnes-ai.cn/v1")
        resp = client.chat.completions.create(
            model="agnes-2.5-flash",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task_prompt},
            ],
            temperature=0.7,
            max_tokens=8192,
            timeout=300,
        )
        content = resp.choices[0].message.content if resp.choices else ""
        if len(content) > 500:
            print(f"   ✅ Agnes 生成成功 ({len(content)} chars)", flush=True)
            return ("agnes-2.5-flash", content)
        print(f"   ⚠️ Agnes 输出太短 ({len(content)} chars)", flush=True)
    except Exception as e:
        err = str(e)
        if "402" in err or "Insufficient Balance" in err:
            print(f"   ⚠️ Agnes 余额不足(402)，切换 deepseek", flush=True)
        elif "401" in err:
            print(f"   ⚠️ Agnes key 无效(401)，切换 deepseek", flush=True)
        else:
            print(f"   ⚠️ Agnes 失败: {str(e)[:100]}", flush=True)
    return None

def try_deepseek():
    """通过 Hermes CLI 用 deepseek 生成"""
    print(f"   🔄 尝试 deepseek-v4-flash...", flush=True)
    try:
        r = subprocess.run(
            ["hermes", "chat", "-q", task_prompt[:4000],
             "-m", "deepseek-v4-flash", "-Q"],
            capture_output=True, text=True, timeout=600
        )
        content = r.stdout.strip()
        stderr = r.stderr.strip()
        
        if r.returncode != 0:
            print(f"   ⚠️ deepseek 失败 (exit={r.returncode}): {stderr[:200]}", flush=True)
            return None
        
        # 过滤掉 session_id 等 Hermes 元数据行
        lines = [l for l in content.split("\n") if not l.startswith("session_id:")]
        content = "\n".join(lines).strip()
        
        if len(content) > 500:
            print(f"   ✅ deepseek 生成成功 ({len(content)} chars)", flush=True)
            return ("deepseek-v4-flash", content)
        else:
            print(f"   ⚠️ deepseek 输出太短 ({len(content)} chars)，stderr: {stderr[:100]}", flush=True)
            if content:
                return ("deepseek-v4-flash", content)
    except subprocess.TimeoutExpired:
        print(f"   ⚠️ deepseek 超时 (600s)", flush=True)
    except Exception as e:
        print(f"   ⚠️ deepseek 异常: {e}", flush=True)
    return None

# ===== 主流程：先 Agnes，402 则 deepseek =====
print("🔄 国学风水7平台内容生成 — 带fallback", flush=True)

result = try_agnes()
if not result:
    result = try_deepseek()

if not result:
    print("❌ 所有模型均失败", flush=True)
    sys.exit(1)

model_used, result_text = result

# 保存完整结果
result_path = f"{output_dir}/7platform_{today}.md"
Path(result_path).write_text(result_text, encoding="utf-8")
print(f"📄 已保存: {result_path}", flush=True)

# 按平台拆分保存
sections = re.split(r"\n(?=###?\s*(?:抖音|快手|小红书|公众号|视频号|知乎|头条))", result_text)
for section in sections:
    if len(section) < 50:
        continue
    first_line = section.split("\n")[0].strip("# ").strip()
    safe_name = re.sub(r'[^\w\u4e00-\u9fff_-]', '_', first_line)[:20].strip("_")
    if safe_name:
        p = f"{output_dir}/{safe_name}_{today}.md"
        Path(p).write_text(section.strip(), encoding="utf-8")
        print(f"   📄 {p} ({len(section)} chars)", flush=True)

print(f"\n===MODEL_USED==={model_used}")
print(f"===OUTPUT==={output_dir}")
print(f"===STATUS===OK")
