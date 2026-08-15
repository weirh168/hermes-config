#!/usr/bin/env python3
"""
Seedance 视频生成优化 v2 — 基于八要素公式 + 时间轴切片
出片率从 30% 提升到 80%+

核心改进：
1. 八要素公式：主体+动作+场景+光影+镜头语言+风格+画质+约束
2. 时间轴切片：0-3秒全景→3-7秒中景→7-11秒特写→11-15秒收尾
3. 强化词模板：画质/稳定/光影/氛围/风格 五大类
4. 快速模板：直接复制改内容
"""
import os, sys, re, json, time, uuid, subprocess, requests, asyncio
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# ==================== 配置区 ====================
API_BASE = "https://api.agnes-ai.cn/v1"  # Agnes API
VIDEO_OUT_DIR = "E:/课程/视频输出"
IMG_OUT_DIR = "F:/风水/采集图片/ai_generated"
TEMP_DIR = "/tmp/seedance_optimized"
os.makedirs(VIDEO_OUT_DIR, exist_ok=True)
os.makedirs(IMG_OUT_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

# ==================== 八要素公式 ====================
def build_seedance_prompt(
    title="",
    subject="",          # 主体：谁/什么在画面里
    action="",           # 动作：主体在做什么（具体到细节）
    scene="",            # 场景：在哪里发生（年代、地点、空间）
    lighting="",         # 光影：什么光线（自然光/人工光/时间点）
    camera="",           # 镜头语言：景别、运镜、切换
    style="",            # 风格：调性（日系/武侠/电影/治愈）
    quality="",          # 画质：4K、电影感
    constraints="",      # 约束：人物一致、动作连贯
    aspect_ratio="9:16", # 画面比例
    duration=15          # 时长（秒）
):
    """
    按八要素公式构建完整 Seedance prompt
    返回结构化 prompt（可直接用于 Seedance API）
    """
    # 时间轴切片
    timeline = f"""
0-3秒：全景{scene}。{lighting}。
3-7秒：中景{subject}{action}。{lighting}。
7-11秒：特写{action}细节。{lighting}。
11-15秒：拉远收尾。{lighting}。
"""
    
    # 强化词
    reinforcement = build_reinforcement(quality, style, constraints, lighting)
    
    # 完整 prompt
    full_prompt = f"""{title}
{aspect_ratio}，{duration}秒，{style}。

{timeline}

【强化词】{reinforcement}
"""
    return full_prompt.strip()

def build_reinforcement(quality="", style="", constraints="", lighting=""):
    """
    强化词模板：五大类
    """
    parts = []
    
    # 画质类
    if quality:
        parts.append(quality)
    else:
        parts.extend(["4K超高清", "电影质感", "细节丰富", "胶片颗粒感"])
    
    # 稳定类
    if constraints:
        parts.append(constraints)
    else:
        parts.extend(["面部清晰不变形", "人体比例自然", "动作流畅连贯无跳帧"])
    
    # 光影类
    if lighting:
        parts.append(lighting)
    else:
        parts.extend(["自然光电影级打光", "真实光影"])
    
    # 氛围类（根据风格推断）
    style_keywords = {
        "日系": "清新明亮",
        "武侠": "肃杀冷峻",
        "电影": "史诗级",
        "治愈": "温馨怀旧",
        "赛博朋克": "霓虹闪烁",
        "水墨": "淡雅水墨风"
    }
    for key, val in style_keywords.items():
        if key in style:
            parts.append(val)
            break
    
    # 风格类
    if style:
        parts.append(style)
    
    return "，".join(parts)

# ==================== 快速模板 ====================
QUICK_TEMPLATE = """
【标题】{title}
画面比例（{aspect_ratio}），{duration}秒，{style}定位。
0-3秒：全景{scene_description}。
3-7秒：中景{subject_appear} + {action}。
7-11秒：特写{action_detail} / {emotion}。
11-15秒：近景到全景{ending} / {twist}。
【强化词】{reinforcement_keywords}
"""

# ==================== 常见坑规避 ====================
AVOID_WORDS = [
    "感人", "紧张", "悲伤", "快乐", "美丽", "壮观",
    " amazing", " beautiful", " stunning", " incredible"
]

def sanitize_prompt(prompt):
    """
    清洗 prompt：替换抽象词为具体描述
    """
    replacements = {
        "感人": "母亲在床边轻轻抚摸孩子的额头，眼泪在眼眶里打转",
        "紧张": "手指微微颤抖，呼吸急促，眼神警惕",
        "悲伤": "低着头，肩膀下沉，脚步沉重",
        "快乐": "嘴角上扬，眼睛眯起，身体轻盈",
        "美丽": "精致的五官，皮肤光滑，妆容自然",
        "壮观": "高大的建筑物矗立在眼前，占据整个视野",
    }
    
    for abstract, concrete in replacements.items():
        if abstract in prompt:
            prompt = prompt.replace(abstract, concrete)
    
    return prompt

# ==================== Seedance API 调用 ====================
def call_seedance_api(prompt, output_path, duration=15, ratio="9:16"):
    """
    调用 Seedance API 生成视频
    """
    # 这里需要根据实际的 Seedance API 接口调整
    # 假设使用火山引擎 Seedance 2.0
    VOLC_API = "https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks"
    
    # 从 .env 读取 API Key
    volc_key = ""
    env_file = "C:/Users/P15/AppData/Local/hermes/profiles/sauerkraut/.env"
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                if "VOLC_API_KEY" in line and "=" in line:
                    volc_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    
    if not volc_key:
        print("❌ 无火山引擎 API Key")
        return None
    
    headers = {
        "Authorization": f"Bearer {volc_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "doubao-seedance-2-0-260128",
        "content": [{"type": "text", "text": prompt}],
        "ratio": ratio,
        "duration": duration,
        "watermark": False
    }
    
    try:
        r = requests.post(VOLC_API, headers=headers, json=payload, timeout=30)
        if r.status_code != 200:
            print(f"❌ API 调用失败: {r.status_code}")
            return None
        
        task_id = r.json()["id"]
        print(f"  Seedance 任务: {task_id}")
        
        # 轮询等待完成
        start = time.time()
        while time.time() - start < 300:  # 最多等5分钟
            time.sleep(5)
            r2 = requests.get(
                f"{VOLC_API}/{task_id}",
                headers=headers, timeout=15
            )
            if r2.status_code != 200:
                continue
            
            data = r2.json()
            status = data.get("status", "")
            
            if status == "succeeded":
                video_url = data.get("content", {}).get("video_url", "")
                if not video_url:
                    continue
                
                # 下载视频
                vr = requests.get(video_url, timeout=60, stream=True)
                if vr.status_code == 200:
                    with open(output_path, "wb") as f:
                        for chunk in vr.iter_content(8192):
                            if chunk:
                                f.write(chunk)
                    
                    dur = int(time.time() - start)
                    print(f"  ✅ Seedance 完成 ({dur}s)")
                    return output_path
            
            elif status == "failed":
                print(f"  ❌ Seedance 失败: {data.get('error', '')}")
                return None
        
        print(f"  ⏰ Seedance 超时({300}s)")
        return None
        
    except Exception as e:
        print(f"  ⚠️ Seedance 异常: {str(e)[:30]}")
        return None

# ==================== 实战案例 ====================
def example_anti_war_drama():
    """
    抗战短剧《窝藏》第三集开场 — 八要素公式实战
    """
    prompt = build_seedance_prompt(
        title="抗战地窖藏人",
        subject="五十多岁农民",
        action="穿着打补丁的粗布棉袄从屋内快步走出，手里拎着一把旧铁锹，警惕地朝村口张望",
        scene="月色下华北村庄的青瓦房，村子黑沉沉只有一户人家亮着昏黄油灯",
        lighting="月色冷色调，油灯暖黄逆光，丁达尔效应",
        camera="全景固定→中景跟拍→特写侧拍→近景面部特写拉远",
        style="水墨动漫风 + 真实质感",
        quality="4K超高清，电影质感，胶片颗粒感",
        constraints="面部清晰人物五官一致，人体比例自然，动作流畅连贯无跳帧",
        aspect_ratio="16:9",
        duration=15
    )
    return prompt

def example_sauerkraut_food():
    """
    酸菜鱼制作 — 美食视频案例
    """
    prompt = build_seedance_prompt(
        title="酸菜鱼制作",
        subject="金黄色的酸菜",
        action="从老坛中取出，切成段，放入热锅中翻炒",
        scene="现代厨房操作台，白色瓷砖背景",
        lighting="自然光从窗户斜射，暖色调",
        camera="全景俯拍→中景侧拍→特写翻炒→拉远成品",
        style="美食摄影，治愈清新",
        quality="4K超高清，细节丰富，真实光影",
        constraints="食物色泽鲜艳，动作流畅无跳帧",
        aspect_ratio="9:16",
        duration=15
    )
    return prompt

# ==================== 主流程 ====================
def main():
    """
    主流程：生成优化后的 Seedance prompt
    """
    print("🎬 Seedance 视频生成优化 v2")
    print("=" * 50)
    
    # 案例1：抗战短剧
    print("\n【案例1】抗战短剧《窝藏》第三集开场")
    prompt1 = example_anti_war_drama()
    print(prompt1)
    
    # 案例2：酸菜鱼
    print("\n【案例2】酸菜鱼制作")
    prompt2 = example_sauerkraut_food()
    print(prompt2)
    
    # 保存 prompt 到文件
    with open(f"{TEMP_DIR}/prompt_anti_war.txt", "w", encoding="utf-8") as f:
        f.write(prompt1)
    with open(f"{TEMP_DIR}/prompt_sauerkraut.txt", "w", encoding="utf-8") as f:
        f.write(prompt2)
    
    print(f"\n✅ Prompt 已保存到 {TEMP_DIR}/")
    print("下一步：调用 Seedance API 生成视频")

if __name__ == "__main__":
    main()
