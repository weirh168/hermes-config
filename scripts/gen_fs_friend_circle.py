#!/usr/bin/env python3
"""
风水朋友圈配图生成 · 七场景轮换 + AI水印清除 + @荣浩说易水印
======================================================
形 → 气 → 位 → 光 → 路 → 材 → 色

用法：
  python3 gen_fs_friend_circle.py <场景编号1-7> [输出路径]

场景对应：
  1=形  2=气  3=位  4=光  5=路  6=材  7=色

输出：1080×1080px，右下角@荣浩说易水印，无AI标签
"""
import sys, os, requests
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

API_KEY = "ark-0cb603fe-1016-49f6-99c0-42e184042243-dcf13"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"

# 七场景轮换提示词
SCENES = {
    1: {  # 形 — 户型格局
        "prompt": "室内户型俯视图，方正格局，动静分区合理，客厅和卧室之间气流顺畅，暖色调家居风格，光线柔和均匀，鸟瞰视角，写实摄影风格，高端室内设计效果图，高清",
        "desc": "形·户型格局"
    },
    2: {  # 气 — 气流/通风
        "prompt": "客厅窗户微开，白色纱帘被微风轻轻吹起，阳光透过纱帘洒在木地板上形成斑驳光影，绿植叶子微微摇曳，舒适宁静氛围，写实摄影风格，室内自然光，高清",
        "desc": "气·通风纳气"
    },
    3: {  # 位 — 位置/布局
        "prompt": "客厅沙发、茶几、电视柜构成合理的U形布局，家具摆放错落有致，中间留出通畅的过道空间，暖光吊灯照明，温馨家居氛围，写实摄影风格，室内设计效果图，高清",
        "desc": "位·家具摆放"
    },
    4: {  # 光 — 采光照明
        "prompt": "室内左右对比，左侧大窗户阳光充足明亮温暖绿植茂盛，右侧窗户小阴暗只有一盏暖色台灯照明，两种光线氛围形成鲜明对比，写实摄影风格，室内设计效果图，光影对比强烈，高清",
        "desc": "光·采光照明"
    },
    5: {  # 路 — 动线/穿堂煞
        "prompt": "一进门正对阳台的现代住宅，大门和阳台之间放着一扇半透明木质屏风隔断，屏风雕刻简约山水纹样，屏风旁是玄关鞋柜，整体暖色调，光线温馨柔和，写实摄影风格，室内设计效果图，高清",
        "desc": "路·穿堂煞"
    },
    6: {  # 材 — 装修材质
        "prompt": "室内装修材质特写，原木色地板纹理、米白色墙面肌理、棉麻沙发面料、陶瓷花瓶表面，不同材质质感层次丰富，自然光侧光拍摄，极简北欧风，写实摄影风格，微距特写，高清",
        "desc": "材·装修材质"
    },
    7: {  # 色 — 色彩搭配
        "prompt": "客厅色彩搭配示范，主色调米白+浅灰，点缀色为墨绿抱枕和姜黄色毯子，墙上挂着一幅抽象暖色调装饰画，整体配色和谐高级，自然光环境，写实摄影风格，室内设计效果图，高清",
        "desc": "色·色彩搭配"
    },
}

def _get_font(size):
    for fp in [
        os.path.expanduser("~/.fonts/msyh.ttc"),       # 微软雅黑
        os.path.expanduser("~/.fonts/simhei.ttf"),      # 黑体
        os.path.expanduser("~/.fonts/simsun.ttc"),      # 宋体
        "/mnt/c/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def remove_ai_watermark(img):
    """清除AI水印（右下角通用区域）"""
    w, h = img.size
    cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    rw, rh = int(w * 0.35), int(h * 0.08)
    x1, y1 = w - rw, h - rh
    mask = np.zeros((h, w), dtype=np.uint8)
    expand = int(w * 0.02)
    mask[max(y1 - expand, 0):h, max(x1 - expand, 0):w] = 255
    result = cv2.inpaint(cv_img, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
    return Image.fromarray(cv2.cvtColor(result, cv2.COLOR_BGR2RGB))


def add_brand_watermark(img):
    """右下角添加 @荣浩说易 水印（白字+深色阴影）"""
    w, h = img.size
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fs = max(int(w * 0.04), 18)
    f = _get_font(fs)
    text = "@荣浩说易"
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    m = int(w * 0.04)
    x, y = w - tw - m, h - th - m
    # 阴影
    d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0, 160))
    # 主字
    d.text((x, y), text, font=f, fill=(255, 255, 255, 230))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def gen(scene_num, output_path=None):
    """完整流程：生图 → 去AI水印 → 加水印 → 缩放到1080"""
    if scene_num not in SCENES:
        available = ", ".join(f"{k}={v['desc']}" for k, v in sorted(SCENES.items()))
        raise ValueError(f"场景编号 {scene_num} 无效。可用：{available}")

    scene = SCENES[scene_num]
    prompt = f"{scene['prompt']}，画面干净无任何文字标签水印"
    print(f"🎨 生图：{scene['desc']}")

    r = requests.post(API_URL, json={
        "model": "doubao-seedream-5-0-260128",
        "prompt": prompt,
        "n": 1,
        "size": "2k"
    }, headers={"Authorization": f"Bearer {API_KEY}"}, timeout=120)

    if r.status_code != 200:
        raise RuntimeError(f"API Error {r.status_code}: {r.text[:200]}")

    url = r.json()["data"][0].get("url", "")
    if not url:
        raise RuntimeError("生图返回无URL")

    img_data = requests.get(url, timeout=30).content
    path = output_path or f"/tmp/fs_friend_circle_{scene_num}.png"

    with open(path, "wb") as f:
        f.write(img_data)

    # 处理流程
    img = Image.open(path).convert("RGB")
    print("  🔍 清除AI水印...")
    img = remove_ai_watermark(img)
    print("  🏷️ 添加@荣浩说易水印...")
    img = add_brand_watermark(img)
    # 缩放到朋友圈尺寸
    img = img.resize((1080, 1080), Image.LANCZOS)
    img.save(path, quality=95)
    print(f"  ✅ 输出：{path} ({os.path.getsize(path) // 1024}KB)")
    return path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    s = int(sys.argv[1])
    o = sys.argv[2] if len(sys.argv) > 2 else None
    gen(s, o)
