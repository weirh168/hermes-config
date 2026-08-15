#!/usr/bin/env python3
"""
酸菜短视频生成器 v6 (Pexels优先版)
配图优先级: Pexels搜图(2s) > 知识库(即时) > Agnes生成(60s)
"""
import requests, json, time, os, sys, subprocess
from moviepy import *

# ===== 配置 =====
PEXELS_KEY = "WUWkw9CzQmkeWLk22QFStfAsRF8Zms0mc6DQob4KNbmR7CGaL7QTllmE"
PEXELS_HEADERS = {"Authorization": PEXELS_KEY}
AGNES_KEY = ""
for line in open(os.path.expanduser('~/.hermes/agnes.env')):
    if 'AGNES_API_KEY' in line and '=' in line:
        AGNES_KEY = line.split('=', 1)[1].strip().strip('"').strip("'")
H_AGNES = {'Authorization': 'Bearer ' + AGNES_KEY, 'Content-Type': 'application/json'}
KB_IMG_DIR = "E:/课程/知识库/05_图片素材/images"
W, H = 720, 1280
TODAY = time.strftime('%Y-%m-%d')
OUTPUT_DIR = f"E:/课程/视频输出/{TODAY}"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def search_pexels(keyword, count=1):
    """从Pexels搜索免费图片(最快2秒)"""
    try:
        r = requests.get(f"https://api.pexels.com/v1/search?query={keyword}&per_page={count}",
            headers=PEXELS_HEADERS, timeout=10)
        photos = r.json().get('photos', [])
        if photos:
            # 取最大的图片
            url = photos[0]['src']['large']  # ~1920px
            alt = photos[0].get('alt', keyword)[:30]
            author = photos[0]['photographer']
            img = requests.get(url, timeout=15)
            if len(img.content) > 20000:  # >20KB
                fname = f"/tmp/pex_{keyword.replace(' ','_')}_{int(time.time())}.jpg"
                with open(fname, 'wb') as f:
                    f.write(img.content)
                print(f'    📸 Pexels: {alt} ({len(img.content)//1024}KB, 摄影:{author})')
                return fname
    except:
        pass
    return None

def search_kb(keyword):
    """从知识库搜索匹配图片(即时)"""
    keyword_cn = {'sauerkraut':'酸菜','clay jar':'老坛','pickled':'酸菜',
                  'cabbage':'酸菜','fermented':'发酵','mustard':'芥菜',
                  'vegetables':'蔬菜','kitchen':'厨房','cooking':'烹饪',
                  'food':'美食','grandma':'传统','farmhouse':'乡村',
                  'natural':'天然','ingredients':'食材'}.get(keyword.lower().split()[0] if keyword.split() else '', '')
    
    if not os.path.exists('E:/课程/知识库/05_图片素材/index.json'):
        return None
    
    idx = json.load(open('E:/课程/知识库/05_图片素材/index.json'))
    for img in idx.get('images', []):
        kws = ' '.join(img.get('keywords', []))
        if keyword_cn and keyword_cn in kws:
            path = f"E:/课程/知识库/05_图片素材/{img['path']}"
            if os.path.exists(path):
                print('    📚 知识库: ' + img['path'])
                return path
    return None

def gen_agnes(prompt, keyword):
    """Agnes文生图(兜底,约60秒)"""
    print(f'    🎨 Agnes生成中(30-60秒)...')
    try:
        r = requests.post('https://apihub.agnes-ai.cn/v1/images/generations',
            headers=H_AGNES, json={
                'model': 'agnes-image-2.1-flash',
                'prompt': prompt,
                'n': 1, 'size': '720x1280'
            }, timeout=120)
        d = r.json()
        if 'data' in d:
            url = d['data'][0].get('url', '')
            img_data = requests.get(url, timeout=30).content
            if len(img_data) > 20000:
                fname = f"/tmp/ag_{keyword}_{int(time.time())}.jpg"
                with open(fname, 'wb') as f:
                    f.write(img_data)
                print(f'    ✅ Agnes: {len(img_data)//1024}KB')
                return fname
    except:
        pass
    return None

def get_image(prompt, keyword, pexels_kw=None):
    """三级降级获取图片: Pexels > 知识库 > Agnes"""
    search_kw = pexels_kw or keyword
    
    # 1️⃣ Pexels搜图 (2秒)
    img = search_pexels(search_kw)
    if img:
        return img
    
    # 2️⃣ 知识库 (即时)
    img = search_kb(keyword)
    if img:
        return img
    
    # 3️⃣ Agnes文生图 (60秒)
    img = gen_agnes(prompt, keyword)
    if img:
        return img
    
    # 终极兜底
    fallback = "E:/课程/知识库/05_图片素材/images/传统酸菜制作_083521_485f76.jpg"
    print(f'    ⚠️ 终极兜底')
    return fallback

def make_video(scenes, voiceover, output_name):
    """合成视频"""
    print(f'\n{"="*40}')
    print(f'🎬 {output_name}')
    print(f'{"="*40}')
    
    # 获取配图 (三级降级)
    images = []
    for prompt, keyword, pexels_kw in scenes:
        start = time.time()
        img = get_image(prompt, keyword, pexels_kw)
        elapsed = time.time() - start
        images.append(img)
        print(f'    ⏱ {elapsed:.0f}s')
    
    print(f'\n📷 配图: {len(images)}张')
    
    # 合成视频
    clips = []
    
    # LOGO片头 (3s)
    logo = ImageClip("E:/课程/知识库/00_产品资料/一品老坛酸菜_LOGO.png").resized(width=400)
    logo_bg = ColorClip(size=(W, H), color=(10, 10, 10)).with_duration(3)
    lc = logo.with_position(("center", "center")).with_duration(3)
    logo_clip = CompositeVideoClip([logo_bg, lc]).with_duration(3)
    logo_clip = logo_clip.with_effects([vfx.FadeIn(1), vfx.FadeOut(0.5)])
    clips.append(logo_clip)
    
    # 内容
    for i, img_path in enumerate(images):
        bg = (ImageClip(img_path).resized(height=H).with_position(("center", "center"))
              .cropped(x1=0, y1=0, width=W, height=H).with_duration(4))
        ov = ColorClip(size=(W, H), color=(0, 0, 0)).with_opacity(0.15).with_duration(4)
        c = CompositeVideoClip([bg, ov]).with_duration(4).with_effects([vfx.FadeIn(0.5)])
        clips.append(c)
    
    # 收尾 (2s)
    end_bg = ColorClip(size=(W, H), color=(10, 10, 10)).with_duration(2)
    el = logo.with_duration(2).with_position(("center", "center"))
    et = (TextClip(text="一品老坛酸菜 · 零添加可溯源",
                   font="C:/Windows/Fonts/msyh.ttc",
                   font_size=28, color="#FFE4B5", text_align="center")
          .with_position(("center", H // 2 + 200)).with_duration(2))
    end_clip = CompositeVideoClip([end_bg, el, et]).with_duration(2)
    end_clip = end_clip.with_effects([vfx.FadeIn(0.5)])
    clips.append(end_clip)
    
    final = concatenate_videoclips(clips, method="compose")
    if os.path.exists(voiceover):
        final = final.with_audio(AudioFileClip(voiceover).with_start(3))
    
    output = f"{OUTPUT_DIR}/{output_name}.mp4"
    final.write_videofile(output, fps=24, codec="libx264", audio_codec="aac",
                          bitrate="3000k", threads=2, preset="medium")
    
    print(f'\n✅ {os.path.basename(output)}')
    return output


if __name__ == '__main__':
    # 每段: (Agnes提示词, 关键词(用于搜索), Pexels搜索词)
    scenes = [
        ("Traditional Chinese sauerkraut in clay jar, golden pickled cabbage", 
         "老坛酸菜", "pickled cabbage traditional"),
        ("Fresh natural vegetables, simple clean ingredients on wooden table", 
         "天然食材", "fresh vegetables ingredients"),
        ("Rustic kitchen, traditional food preparation, warm atmosphere", 
         "传统厨房", "traditional kitchen cooking"),
    ]
    
    video = make_video(
        scenes=scenes,
        voiceover="/tmp/voiceover_golden.mp3",
        output_name=f"一品老坛酸菜_Pexels版_{TODAY}"
    )
    
    # 微信推送
    subprocess.run(['python3', 'C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py',
                    '--file', video], timeout=30)
    print('📱 已推送微信')
