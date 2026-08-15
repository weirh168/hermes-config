#!/usr/bin/env python3
"""朋友圈配图水印工具 - 已禁用（用户要求只保留品牌印章，不加水印）

历史：原功能为右下角添加 @荣浩说易 文字水印。
2026-07-30 用户确定：所有配图只叠加红色太极品牌图，不再加文字水印。
"""
import sys

def add_watermark(input_path, output_path=None):
    """无操作——文字水印已禁用，仅返回原图路径"""
    out = output_path or input_path
    print(f"⏭️  文字水印已禁用（用户要求只保留品牌印章）: {out}")
    return out

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/friend_circle_img.png"
    out = sys.argv[2] if len(sys.argv) > 2 else path
    add_watermark(path, out)
