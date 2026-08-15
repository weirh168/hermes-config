#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""品牌印章叠加: 给配图右下角叠加"荣浩说易"印章图标"""
import os
import sys
from PIL import Image, ImageDraw

SEAL = r"C:\Users\P15\AppData\Local\hermes\pyq_imgs\brand_seal.png"


def add_seal(img_path, out_path=None, ratio=0.17, margin=30, white_border=6):
    """在图片右下角叠加品牌印章"""
    img = Image.open(img_path).convert("RGB")
    seal = Image.open(SEAL).convert("RGBA")

    w = int(img.width * ratio)
    h = int(w * seal.height / seal.width)
    seal = seal.resize((w, h), Image.LANCZOS)

    # 白边(印章感)
    canvas = Image.new("RGBA", (w + white_border * 2, h + white_border * 2), (255, 255, 255, 0))
    # 白色圆角底
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([0, 0, canvas.width - 1, canvas.height - 1],
                           radius=12, fill=(255, 255, 255, 230))
    canvas.alpha_composite(seal, (white_border, white_border))

    pos = (img.width - canvas.width - margin, img.height - canvas.height - margin)
    img.paste(canvas, pos, canvas)
    img.save(out_path or img_path, "PNG")
    return out_path or img_path


if __name__ == "__main__":
    target = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    r = add_seal(target, out)
    print("已叠加品牌印章:", r)
