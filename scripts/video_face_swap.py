#!/usr/bin/env python3
"""
荣浩说易 - 视频换脸工具
====================
基于InsightFace + inswapper，逐帧处理视频

用法:
  python3 video_face_swap.py 源脸.jpg 目标视频.mp4 -o 输出.mp4
  python3 video_face_swap.py 源脸.jpg 目标视频.mp4 -o 输出.mp4 --keep-audio
  python3 video_face_swap.py --check
"""

import argparse
import cv2
import numpy as np
import os
import sys
import tempfile
from pathlib import Path


def get_model_path() -> str:
    home = os.path.expanduser("~")
    return os.path.join(home, ".insightface", "models", "inswapper_128.onnx")


def check_model() -> bool:
    model = get_model_path()
    return os.path.exists(model) and os.path.getsize(model) > 100_000_000


def load_models():
    from insightface.app import FaceAnalysis
    from insightface.model_zoo import get_model
    
    model_path = get_model_path()
    
    print("[*] 加载人脸检测模型...")
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))
    
    print("[*] 加载换脸模型...")
    swapper = get_model(str(model_path))
    
    return app, swapper


def swap_face_in_frame(frame: np.ndarray, src_face, app, swapper) -> np.ndarray:
    """对单帧进行换脸"""
    faces = app.get(frame)
    if len(faces) == 0:
        return frame
    result = frame.copy()
    for face in faces:
        result = swapper.get(result, face, src_face, paste_back=True)
    return result


def process_video(source_img: str, target_video: str, output: str, keep_audio: bool = True):
    """视频逐帧换脸"""
    import subprocess
    
    app, swapper = load_models()
    
    # 读取源脸
    src = cv2.imread(source_img)
    if src is None:
        print(f"❌ 无法读取源图片: {source_img}")
        sys.exit(1)
    
    src_faces = app.get(src)
    if len(src_faces) == 0:
        print("❌ 源图片未检测到人脸")
        sys.exit(1)
    src_face = src_faces[0]
    print(f"  [*] 源脸检测: 置信度={src_face.det_score:.3f}")
    
    # 打开视频
    cap = cv2.VideoCapture(target_video)
    if not cap.isOpened():
        print(f"❌ 无法打开视频: {target_video}")
        sys.exit(1)
    
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"  视频: {w}x{h} {fps}fps {total_frames}帧")
    
    # 输出视频（先输出到临时无音频文件）
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    temp_out = output + ".temp.mp4"
    writer = cv2.VideoWriter(temp_out, fourcc, fps, (w, h))
    
    frame_idx = 0
    last_pct = -1
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        result = swap_face_in_frame(frame, src_face, app, swapper)
        writer.write(result)
        
        frame_idx += 1
        pct = int(frame_idx / total_frames * 100)
        if pct != last_pct and pct % 10 == 0:
            print(f"   {pct}% ({frame_idx}/{total_frames})", flush=True)
            last_pct = pct
    
    cap.release()
    writer.release()
    
    # 如果有音频，合并
    if keep_audio:
        print("  [*] 合并音频...")
        cmd = [
            "ffmpeg", "-y",
            "-i", temp_out,
            "-i", target_video,
            "-c:v", "copy", "-c:a", "aac", "-map", "0:v:0", "-map", "1:a:0",
            "-shortest", output
        ]
        subprocess.run(cmd, capture_output=True)
        os.remove(temp_out)
    else:
        os.rename(temp_out, output)
    
    print(f"\n✅ 视频换脸完成！输出: {output}")


def main():
    parser = argparse.ArgumentParser(description="荣浩说易 - 视频换脸工具")
    parser.add_argument("source", nargs="?", help="源人脸图片")
    parser.add_argument("target", nargs="?", help="目标视频文件")
    parser.add_argument("--output", "-o", default=None, help="输出视频路径")
    parser.add_argument("--no-audio", action="store_true", help="不保留音频")
    parser.add_argument("--check", action="store_true", help="检查模型状态")
    
    args = parser.parse_args()
    
    if args.check:
        if check_model():
            model = get_model_path()
            print(f"✅ 模型就位: {model} ({os.path.getsize(model)/1024/1024:.0f}MB)")
            from insightface.model_zoo import get_model
            m = get_model(str(model))
            print(f"✅ 模型加载正常")
        else:
            print(f"❌ 模型未找到")
        return
    
    if not args.source or not args.target:
        parser.print_help()
        return
    
    output = args.output or f"swap_{Path(args.target).stem}.mp4"
    
    if not check_model():
        print("❌ 换脸模型未就位！")
        sys.exit(1)
    
    process_video(args.source, args.target, output, keep_audio=not args.no_audio)


if __name__ == "__main__":
    main()
