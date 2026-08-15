#!/usr/bin/env python3
"""朋友圈配图生成+AI标签清除+@荣浩说易水印 一体化"""
import sys, os, requests
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

API_KEY = "ark-0cb603fe-1016-49f6-99c0-42e184042243-dcf13"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"

SCENES = {
    1: ("木桌上放着一个太极石雕", "偏右构图"),
    2: ("书房桌面上放着太极书镇压纸", "偏左构图"),
    3: ("中式茶席上放着一个太极纹陶瓷茶杯", "偏右下构图"),
    4: ("庭院青石板上放着一个太极石雕", "偏左构图"),
    5: ("木制书架上放着一个太极木雕摆件", "偏右上构图"),
    6: ("老式窗台上放着一面太极铜镜", "偏左下构图"),
}

def _get_font(size):
    for fp in ["/mnt/c/Windows/Fonts/msyh.ttc",
               "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
               "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
               "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"]:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()

def remove_ai_watermark(img):
    """用OpenCV图像修复算法清除AI水印区域"""
    w, h = img.size
    # 转OpenCV格式
    cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    
    # "由AI生成"标签在右下角，覆盖范围约宽35%、高8%
    rw, rh = int(w * 0.35), int(h * 0.08)
    x1, y1 = w - rw, h - rh
    
    # 创建修复蒙版（白色=需要修复的区域）
    mask = np.zeros((h, w), dtype=np.uint8)
    # 稍微扩大修复区域，让过渡更自然
    expand = int(w * 0.02)
    mask[max(y1-expand,0):h, max(x1-expand,0):w] = 255
    
    # OpenCV 图像修复（TELEA算法）
    result = cv2.inpaint(cv_img, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
    
    return Image.fromarray(cv2.cvtColor(result, cv2.COLOR_BGR2RGB))

def add_watermark(img):
    w, h = img.size
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fs = max(int(w * 0.04), 18)
    f = _get_font(fs)
    text = "@荣浩说易"
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    m = int(w * 0.04)
    x, y = w - tw - m, h - th - m
    # 深色阴影（右下偏移2px）
    d.text((x+2, y+2), text, font=f, fill=(0, 0, 0, 160))
    # 白色主文字
    d.text((x, y), text, font=f, fill=(255, 255, 255, 230))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

def gen(scene_num, output_path="/tmp/friend_circle_img.png"):
    scene, comp = SCENES.get(scene_num, SCENES[1])
    prompt = f"{scene}，{comp}，静物实景照片风格，太极实物不悬浮，留白充足可叠文字，自然光偏暖色调，写实摄影质感，高清，画面干净无任何文字标签水印"
    
    r = requests.post(API_URL, json={
        "model": "doubao-seedream-5-0-260128",
        "prompt": prompt, "n": 1, "size": "2k"
    }, headers={"Authorization": f"Bearer {API_KEY}"}, timeout=120)
    
    if r.status_code != 200:
        raise RuntimeError(f"API Error: {r.status_code}")
    url = r.json()['data'][0].get('url', '')
    if not url:
        raise RuntimeError("No URL")
    
    requests.get(url, timeout=30).content
    with open(output_path, 'wb') as f:
        f.write(requests.get(url, timeout=30).content)
    
    # 清除AI标签 + 加水印
    img = Image.open(output_path).convert("RGB")
    img = remove_ai_watermark(img)
    img = add_watermark(img)
    img.save(output_path, quality=95)
    print(f"✅ {output_path}")
    return output_path

if __name__ == "__main__":
    s = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    o = sys.argv[2] if len(sys.argv) > 2 else "/tmp/friend_circle_img.png"
    gen(s, o)
