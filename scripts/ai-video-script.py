#!/usr/bin/env python3
"""
AI 每日视频脚本生成器
调用 DeepSeek API 自动生成每日短视频脚本（话题+配音+场景）
输出 JSON 格式，供 daily-video-pipeline.py 使用
"""
import json, os, sys, re, requests
from datetime import datetime

# DeepSeek API 配置
DEEPSEEK_KEY = ""
# 从多种来源获取 key
_sources = [
    os.environ.get("DEEPSEEK_API_KEY", ""),
    os.environ.get("DEEPSEEK_API_KEY_2", ""),
]
for src in _sources:
    if src and src != "***" and len(src) > 10:
        DEEPSEEK_KEY = src
        break
if not DEEPSEEK_KEY:
    # 从 config.yaml 读取
    import subprocess
    r = subprocess.run(
        ["grep", "-A2", "deepseek", "C:/Users/P15/AppData/Local/hermes/profiles/mingli/config.yaml"],
        capture_output=True, text=True, timeout=5
    )
    for line in r.stdout.split("\n"):
        if "api_key" in line:
            k = line.split(":", 1)[1].strip().strip("\"'")
            if k and k != "***" and len(k) > 10:
                DEEPSEEK_KEY = k
                break

API_URL = "https://api.deepseek.com/v1/chat/completions"
HEADERS = {
    "Authorization": f"Bearer {DEEPSEEK_KEY}",
    "Content-Type": "application/json"
}

# ===== 话题领域（提示 AI 用） =====
DOMAINS = ["命理知识", "酸菜文化", "人生感悟"]
TODAY = datetime.now().strftime("%Y-%m-%d")


def pick_domain():
    """按日期轮换领域"""
    day_idx = datetime.now().timetuple().tm_yday % len(DOMAINS)
    return DOMAINS[day_idx]


def generate_script(domain=None):
    """调用 DeepSeek 生成视频脚本"""
    if not domain:
        domain = pick_domain()
    
    system_prompt = f"""你是一个短视频脚本创作专家。今天是{TODAY}。
请为「{domain}」领域创作一条30秒竖屏短视频脚本。

要求：
1. 输出严格 JSON 格式，不要任何其他文字
2. title: 吸引眼球的标题（10字以内）
3. narration: 配音文案（60-80字，口语化，有感染力）
4. scenes: 3个场景的 Pexels 英文搜索词，用 || 分隔
   - 每个场景词要能搜到高质量图片
   - 用英文，覆盖不同视觉角度

JSON格式:
{{"title": "...", "narration": "...", "scenes": "scene1||scene2||scene3"}}"""

    user_prompt = f"为{domain}创作一条30秒竖屏短视频脚本，今天{TODAY}。"

    try:
        r = requests.post(
            API_URL, headers=HEADERS, json={
                "model": "deepseek-v4-flash",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.8,
                "max_tokens": 500
            },
            timeout=30
        )
        
        if r.status_code != 200:
            print(f"❌ API错误: {r.status_code} {r.text[:200]}", file=sys.stderr)
            return None
        
        content = r.json()["choices"][0]["message"]["content"]
        
        # 提取 JSON
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            # 验证
            if data.get("title") and data.get("narration") and data.get("scenes"):
                data["domain"] = domain
                data["date"] = TODAY
                return data
        
        print(f"❌ JSON解析失败: {content[:200]}", file=sys.stderr)
        return None
        
    except Exception as e:
        print(f"❌ 调用API失败: {e}", file=sys.stderr)
        return None


if __name__ == "__main__":
    domain = sys.argv[1] if len(sys.argv) > 1 else None
    
    script = generate_script(domain)
    if script:
        print(json.dumps(script, ensure_ascii=False, indent=2))
    else:
        # 兜底: 用预置内容
        fallbacks = {
            "命理知识": {
                "title": "八字到底准不准",
                "narration": "很多人问我，八字算命到底准不准？其实八字不是迷信，它是古人对自然规律的一种总结。每个人出生时天地之间的气场决定了你的先天禀赋。八字看的不是命运，而是性格的倾向和能量的分布。",
                "scenes": "Chinese fortune telling ancient scroll||Yin Yang symbol calligraphy||Chinese Ba Zi astrology reading",
                "domain": "命理知识",
                "date": TODAY
            },
            "酸菜文化": {
                "title": "酸菜的前世今生",
                "narration": "酸菜的历史可以追溯到三千年前。从北方的酸菜白肉到南方的酸菜鱼，从四川老坛酸菜到东北酸菜炖粉条，酸菜征服了整个中国的味蕾。零添加自然发酵，才是好酸菜的本味。",
                "scenes": "traditional Chinese pickled cabbage clay jar||Chinese cuisine sauerkraut fish||natural fermented vegetables",
                "domain": "酸菜文化",
                "date": TODAY
            },
            "人生感悟": {
                "title": "人生就像腌酸菜",
                "narration": "人生就像腌酸菜。刚入坛的时候又硬又生涩，但只要给时间，在盐水中慢慢发酵，就会变得柔软、金黄、有味道。人也是一样，经历过的苦难不会白费，都会被时间发酵成智慧。",
                "scenes": "philosophical wisdom patience fermentation||life lesson Chinese proverb||zen simple living peace",
                "domain": "人生感悟",
                "date": TODAY
            }
        }
        script = fallbacks.get(domain or pick_domain(), fallbacks["人生感悟"])
        print(json.dumps(script, ensure_ascii=False, indent=2), file=sys.stderr)
        print(json.dumps(script, ensure_ascii=False, indent=2))
