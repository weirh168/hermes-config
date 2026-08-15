#!/usr/bin/env python3
"""30秒风水视频自动生成 - 小五狼模板"""
import requests, json, os, base64, time

# 配置
DOUBAO_KEY = "ark-0cb603fe-1016-49f6-99c0-42e184042243-dcf13"
DOUBAO_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
TTS_KEY = "098f37f9-b261-40f5-8210-3213357842cb"
TTS_URL = "https://openspeech.bytedance.com/api/v3/tts/create"

OUTPUT_DIR = "/tmp/fengshui_video"
os.makedirs(OUTPUT_DIR, exist_ok=True)

SCENES = {
    "hook": {
        "prompt": "现代住宅大门正对阳台的室内实景照片，大门和阳台窗户在一条直线上，穿堂风明显，光线从阳台射入，简约装修风格，写实摄影，高清，室内设计效果图",
        "text": "你家开门正对阳台或窗户吗？"
    },
    "title_card": {
        "prompt": "白色背景上黑色大号书法字体'穿堂煞'，下方英文'ENERGY LEAK'，右上角'#1/7'，极简设计，高端排版，干净整洁，无其他元素",
        "text": "穿堂煞   ENERGY LEAK   #1/7"
    },
    "explain": {
        "prompt": "室内透视图，气流从大门穿过客厅直通阳台的动画示意效果，半透明蓝色气流线条，现代家居背景，暖色调，写实渲染",
        "text": "气流穿堂而过。财气留不住，人也容易疲惫。"
    },
    "compare_good": {
        "prompt": "室内玄关处，一扇半透明木质屏风隔断挡在大门和客厅之间，屏风上有山水纹样雕刻，暖光台灯，温馨舒适，写实摄影",
        "text": "好的布局：玄关遮挡，气聚而不散。"
    },
    "compare_bad": {
        "prompt": "室内全景，大门直对阳台无任何遮挡，气流直通，冷色调，空旷冷清，写实室内摄影，略显萧条感",
        "text": "差的布局：一览无余，气散财散。"
    },
    "solution": {
        "prompt": "三种穿堂煞解决方案并排展示：①木雕屏风 ②玄关柜 ③大型绿植（天堂鸟/发财树），北欧家居风格，自然光，写实摄影，产品展示风格",
        "text": "三招化解：屏风隔断、玄关柜、大型绿植。挡住气流，留住好运。"
    },
    "ending": {
        "prompt": "室内温馨客厅，阳光透过窗帘洒在木地板上，绿植角落，宁静舒适氛围，写实摄影，暖色调，高清",
        "text": "你家中了几条？评论区告诉我。关注荣浩说易，每天一条风水知识。"
    }
}

# 生图
print("🎨 生成配图...")
for name, scene in SCENES.items():
    print(f"  → {name}...", end=" ")
    r = requests.post(DOUBAO_URL, json={
        "model": "doubao-seedream-5-0-260128",
        "prompt": scene["prompt"] + "，画面干净无任何文字标签水印",
        "n": 1,
        "size": "1920x1920"
    }, headers={"Authorization": f"Bearer {DOUBAO_KEY}"}, timeout=120)
    
    if r.status_code == 200:
        url = r.json()["data"][0].get("url", "")
        if url:
            img_data = requests.get(url, timeout=30).content
            path = f"{OUTPUT_DIR}/{name}.jpg"
            with open(path, "wb") as f:
                f.write(img_data)
            print(f"✅ ({len(img_data)//1024}KB)")
        else:
            print("❌ 无URL")
    else:
        print(f"❌ {r.status_code}")

# 合成TTS（用voice_synth.py的正确格式）
print("\n🗣️ 合成旁白...")
full_text = "。".join(s["text"] for s in SCENES.values())
headers = {
    "X-Api-Key": TTS_KEY,
    "X-Api-Request-Id": str(int(time.time())),
    "Content-Type": "application/json",
}
body = {
    "model": "seed-audio-1.0",
    "text_prompt": full_text,
    "audio_config": {
        "format": "mp3",
        "sample_rate": 24000,
    },
    "watermark": {},
}
r = requests.post(TTS_URL, headers=headers, json=body, timeout=30)
if r.status_code == 200:
    audio = base64.b64decode(r.json().get("audio", ""))
    if audio:
        with open(f"{OUTPUT_DIR}/narration.mp3", "wb") as f:
            f.write(audio)
        print(f"✅ TTS完成 ({len(audio)//1024}KB)")
    else:
        print(f"❌ TTS: 无音频数据")
else:
    print(f"❌ TTS失败: {r.status_code} {r.text[:200]}")

print(f"\n📁 输出目录: {OUTPUT_DIR}")
print(f"   文件: {os.listdir(OUTPUT_DIR)}")
