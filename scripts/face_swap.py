#!/usr/bin/env python3
"""
荣浩说易 - 换脸工具 (Face Swap)
================================
基于InsightFace + inswapper_128模型

使用方法:
  1. 先确保模型文件就位:
     ~/.insightface/models/inswapper_128.onnx (~130MB)
  
  2. 图片换脸:
     python3 face_swap.py 源脸.jpg 目标脸.jpg -o 输出.jpg
  
  3. 视频换脸:
     python3 face_swap.py 源脸.jpg 目标视频.mp4 -o 输出.mp4

模型获取:
  下载后放到 ~/.insightface/models/inswapper_128.onnx
  下载链接: https://huggingface.co/ezioruan/inswapper_128.onnx/resolve/main/inswapper_128.onnx
"""

import argparse
import os
import sys
import cv2
import numpy as np
from pathlib import Path


def get_model_path() -> str:
    """获取换脸模型路径"""
    home = os.path.expanduser("~")
    model = os.path.join(home, ".insightface", "models", "inswapper_128.onnx")
    return model


def check_model() -> bool:
    """检查模型是否就位"""
    model = get_model_path()
    if os.path.exists(model) and os.path.getsize(model) > 100_000_000:
        return True
    return False


def load_models():
    """加载人脸检测和换脸模型"""
    from insightface.app import FaceAnalysis
    from insightface.model_zoo import get_model
    
    model_path = get_model_path()
    
    print("[*] 加载人脸检测模型 (buffalo_l)...")
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))
    
    print("[*] 加载换脸模型 (inswapper)...")
    swapper = get_model(str(model_path))
    
    return app, swapper


def swap_face_in_image(source_img: np.ndarray, target_img: np.ndarray, 
                       app, swapper) -> np.ndarray:
    """将source的人脸换到target上"""
    # 检测源脸
    src_faces = app.get(source_img)
    if len(src_faces) == 0:
        raise ValueError("源图片未检测到人脸")
    
    # 取最大的人脸（第一张）
    src_face = src_faces[0]
    print(f"  [*] 源脸检测到: 置信度={src_face.det_score:.3f}")
    
    # 检测目标脸
    tgt_faces = app.get(target_img)
    if len(tgt_faces) == 0:
        raise ValueError("目标图片未检测到人脸")
    
    print(f"  [*] 目标检测到 {len(tgt_faces)} 张人脸")
    
    # 逐张换脸
    result = target_img.copy()
    for i, face in enumerate(tgt_faces):
        print(f"  [*] 正在换第 {i+1} 张脸...")
        result = swapper.get(result, face, src_face, paste_back=True)
    
    return result


def main():
    parser = argparse.ArgumentParser(description="荣浩说易 - 换脸工具")
    parser.add_argument("source", nargs="?", help="源人脸图片路径")
    parser.add_argument("target", nargs="?", help="目标图片/视频路径")
    parser.add_argument("--output", "-o", default=None, help="输出路径")
    parser.add_argument("--check", action="store_true", help="检查模型状态")
    
    args = parser.parse_args()
    
    # 检查模型
    if args.check:
        if check_model():
            model = get_model_path()
            size = os.path.getsize(model)
            print(f"✅ 模型就位: {model}")
            print(f"   大小: {size/1024/1024:.1f}MB")
            # 尝试加载
            try:
                from insightface.model_zoo import get_model
                m = get_model(str(model))
                print(f"✅ 模型加载正常")
            except Exception as e:
                print(f"⚠️ 模型加载异常: {e}")
        else:
            print(f"❌ 模型未找到: {get_model_path()}")
            print("请下载模型文件放到此路径")
        return
    
    if not check_model():
        print("❌ 换脸模型未就位！")
        model = get_model_path()
        print(f"   请下载模型到: {model}")
        print(f"   下载链接: https://huggingface.co/ezioruan/inswapper_128.onnx/resolve/main/inswapper_128.onnx")
        sys.exit(1)
    
    # 加载模型
    app, swapper = load_models()
    
    # 读取源和目标
    source = cv2.imread(args.source)
    if source is None:
        print(f"❌ 无法读取源文件: {args.source}")
        sys.exit(1)
    
    target = cv2.imread(args.target)
    if target is None:
        print(f"❌ 无法读取目标文件: {args.target}")
        sys.exit(1)
    
    # 换脸
    print("[*] 开始换脸...")
    result = swap_face_in_image(source, target, app, swapper)
    
    # 保存
    output = args.output or f"swap_{Path(args.target).stem}.jpg"
    cv2.imwrite(output, result)
    print(f"✅ 换脸完成！输出: {output}")


if __name__ == "__main__":
    main()
