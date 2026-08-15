#!/usr/bin/env python3
"""
每日短视频 Remotion 渲染器
用 OpenMontage Remotion 引擎替代 moviepy，实现高质量动画短视频

用法:
  python daily-video-remotion.py \
    --title "人生就像腌酸菜" \
    --narration "真正厉害的人..." \
    --scenes "老人开坛||酸菜特写||现代餐桌" \
    --output "命理短剧_20260721"
"""
import sys, os, json, subprocess, requests, time, asyncio
from datetime import datetime
import edge_tts

PEXELS_KEY = "WUWkw9CzQmkeWLk22QFStfAsRF8Zms0mc6DQob4KNbmR7CGaL7QTllmE"
PEXELS_HEADERS = {"Authorization": PEXELS_KEY}
TODAY = datetime.now().strftime("%Y-%m-%d")
OUTPUT_DIR = f"E:/课程/视频输出/{TODAY}"
REMOTION_DIR = "C:/Users/P15/AppData/Local/hermes/workspace/OpenMontage/remotion-composer"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def parse_args():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="每日一悟")
    ap.add_argument("--narration", default="")
    ap.add_argument("--scenes", default="", help="场景描述, 用 || 分隔")
    ap.add_argument("--output", default=f"每日视频_Remotion_{TODAY}")
    ap.add_argument("--lang", default="zh-CN-XiaoxiaoNeural")
    return ap.parse_args()


def search_pexels(keyword):
    """Pexels 免费图片搜索 → 复制到 remotion public/"""
    try:
        r = requests.get(
            f"https://api.pexels.com/v1/search?query={keyword}&per_page=3",
            headers=PEXELS_HEADERS, timeout=10
        )
        photos = r.json().get("photos", [])
        if photos:
            url = photos[0]["src"]["large"]
            alt = photos[0].get("alt", keyword)[:30]
            author = photos[0]["photographer"]
            img_data = requests.get(url, timeout=15).content
            if len(img_data) > 20000:
                ts = int(time.time())
                fname = f"pex_{keyword.replace(' ','_')}_{ts}.jpg"
                # 复制到 Remotion public/
                public_path = os.path.join(REMOTION_DIR, "public", fname)
                with open(public_path, "wb") as f:
                    f.write(img_data)
                print(f"  📸 Pexels: {alt} ({len(img_data)//1024}KB, 摄影:{author})")
                return fname  # 相对路径，Remotion用 staticFile()
    except Exception as e:
        print(f"  ⚠️ Pexels搜索失败: {e}")
    return None


def gen_tts(text, voice, output_path):
    """Edge TTS 配音 → 复制到 remotion public/"""
    print(f"  🎤 生成配音 ({len(text)}字)...")
    try:
        async def _do():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(output_path)
        asyncio.run(_do())
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
            audio_name = os.path.basename(output_path)
            public_audio = os.path.join(REMOTION_DIR, "public", audio_name)
            import shutil
            shutil.copy2(output_path, public_audio)
            print(f"  ✅ 配音: {os.path.getsize(output_path)//1024}KB")
            return audio_name  # 相对路径
    except Exception as e:
        print(f"  ❌ TTS失败: {e}")
    return None


def render_remotion(props, output_path):
    """调用 Remotion CLI 渲染视频"""
    props_json = json.dumps(props, ensure_ascii=False)
    
    cmd = [
        "npx", "remotion", "render",
        "src/index.tsx", "DailyShort",
        output_path,
        "--props", props_json,
    ]
    
    print(f"  🎬 Remotion 渲染中 ({len(props.get('narration',''))}字, {len(props.get('images',[]))}张图)...")
    start = time.time()
    
    r = subprocess.run(cmd, cwd=REMOTION_DIR, capture_output=True, text=True, timeout=300)
    
    elapsed = time.time() - start
    if r.returncode == 0 and os.path.exists(output_path):
        size_mb = os.path.getsize(output_path) / 1024 / 1024
        print(f"  ✅ 渲染完成 ({elapsed:.0f}s, {size_mb:.1f}MB)")
        return True
    else:
        print(f"  ❌ Remotion渲染失败 ({elapsed:.0f}s)")
        if r.stderr:
            print(f"     {r.stderr[-300:]}")
        return False


def push_wechat(video_path):
    """推送到微信"""
    push_script = "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py"
    if os.path.exists(push_script):
        subprocess.run([sys.executable, push_script, "--file", video_path], timeout=30)
        print("  📱 已推送微信")


if __name__ == "__main__":
    args = parse_args()
    
    # 1. 搜图
    scenes = [s.strip() for s in args.scenes.split("||") if s.strip()]
    if not scenes:
        scenes = ["inspirational", "wisdom", "life"]
    
    images = []
    for s in scenes:
        img = search_pexels(s)
        if img:
            images.append(img)
    
    if not images:
        print("  ⚠️ 无可用图片，使用纯色背景")
    
    # 2. TTS 配音
    tts_path = f"/tmp/tts_remotion_{int(time.time())}.mp3"
    audio_src = gen_tts(args.narration, args.lang, tts_path)
    
    # 3. Remotion 渲染
    output = f"{OUTPUT_DIR}/{args.output}.mp4"
    props = {
        "title": args.title,
        "narration": args.narration,
        "images": images,
        "audioSrc": audio_src,
        "sentenceDuration": 4,
    }
    
    ok = render_remotion(props, output)
    
    if ok:
        # 4. 推微信
        push_wechat(output)
        print(f"\n🎉 完成: {output}")
    else:
        print(f"\n❌ 渲染失败，回退到 moviepy 流水线")
        # 兜底: 调用 moviepy 版
        subprocess.run([
            sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/daily-video-pipeline.py",
            "--title", args.title,
            "--narration", args.narration,
            "--scenes", args.scenes,
            "--output", args.output,
        ], timeout=300)
