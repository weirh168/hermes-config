#!/usr/bin/env python3
"""
荣浩说易 - 视频换脸工具 (CUDA版)
=================================
基于InsightFace + inswapper，GPU加速逐帧处理视频

用法:
  python3 video_face_swap_cuda.py 源脸.jpg 目标视频.mp4 -o 输出.mp4
  python3 video_face_swap_cuda.py 源脸.jpg 目标视频.mp4 --no-audio
  python3 video_face_swap_cuda.py --benchmark
"""

import argparse
import cv2
import numpy as np
import os
import sys
import time
import subprocess
from pathlib import Path


def get_model_path() -> str:
    home = os.path.expanduser("~")
    return os.path.join(home, ".insightface", "models", "inswapper_128.onnx")


def check_model() -> bool:
    model = get_model_path()
    return os.path.exists(model) and os.path.getsize(model) > 100_000_000


def load_models(use_gpu: bool = True):
    from insightface.app import FaceAnalysis
    from insightface.model_zoo import get_model

    model_path = get_model_path()
    providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if use_gpu else ["CPUExecutionProvider"]

    t0 = time.time()
    print(f"[*] 加载人脸检测模型... (GPU={'是' if use_gpu else '否'})", flush=True)
    app = FaceAnalysis(name="buffalo_l", providers=providers)
    app.prepare(ctx_id=0, det_size=(640, 640))
    print(f"    检测模型: {time.time()-t0:.1f}s", flush=True)

    print("[*] 加载换脸模型...", flush=True)
    swapper = get_model(str(model_path), providers=providers)
    print(f"    换脸模型: {time.time()-t0:.1f}s", flush=True)

    return app, swapper


def process_video(source_img: str, target_video: str, output: str,
                  use_gpu: bool = True, keep_audio: bool = True,
                  skip_frames: int = 0):
    """视频逐帧换脸"""
    app, swapper = load_models(use_gpu)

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

    # 性能统计
    frame_idx = 0
    processed = 0
    face_frames = 0
    last_pct = -1
    t_start = time.time()
    t_frame_start = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 跳帧处理（每隔 N 帧处理一帧，其余复制原帧）
        if skip_frames > 0 and frame_idx % (skip_frames + 1) != 0:
            writer.write(frame)
            frame_idx += 1
            continue

        # 换脸
        faces = app.get(frame)
        result = frame.copy()
        if len(faces) > 0:
            for face in faces:
                result = swapper.get(result, face, src_face, paste_back=True)
            face_frames += 1

        writer.write(result)
        processed += 1
        frame_idx += 1

        # 进度
        pct = int(frame_idx / total_frames * 100)
        elapsed = time.time() - t_start
        fps_avg = processed / elapsed if elapsed > 0 else 0
        if pct != last_pct and pct % 5 == 0:
            eta = (total_frames - frame_idx) / fps_avg if fps_avg > 0 else 0
            print(f"   {pct}% ({frame_idx}/{total_frames}) | "
                  f"{fps_avg:.1f} fps | ETA {eta:.0f}s", flush=True)
            last_pct = pct

    cap.release()
    writer.release()

    total_t = time.time() - t_start
    print(f"\n  ── 统计 ──")
    print(f"  处理帧: {processed}/{total_frames}")
    print(f"  含人脸帧: {face_frames}")
    print(f"  总耗时: {total_t:.1f}s")
    print(f"  平均: {processed/total_t:.1f} fps")

    # 合并音频
    if keep_audio:
        print("  [*] 合并音频...", flush=True)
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


def benchmark():
    """性能基准测试"""
    print("=" * 50)
    print("Face Swap CUDA 基准测试")
    print("=" * 50)

    img_path = "/tmp/source_new.jpg"
    if not os.path.exists(img_path):
        print("❌ 测试图片不存在，跳过基准测试")
        return

    for use_gpu in [True, False]:
        print(f"\n── {'GPU (CUDA)' if use_gpu else 'CPU'} ──")
        app, swapper = load_models(use_gpu)

        img = cv2.imread(img_path)
        t0 = time.time()
        img_faces = app.get(img)
        print(f"  人脸检测: {time.time()-t0:.3f}s")

        if len(img_faces) == 0:
            print("  ❌ 未检测到人脸")
            continue

        # 重复换脸 10 次
        test_img = cv2.imread("/tmp/target_face.jpg")
        test_faces = app.get(test_img)

        t1 = time.time()
        n = 20
        for i in range(n):
            if len(test_faces) > 0:
                _ = swapper.get(test_img, test_faces[0], img_faces[0], paste_back=True)
        t = time.time() - t1
        print(f"  换脸 {n}次: {t:.3f}s (平均 {t/n*1000:.1f}ms/次)")
        print(f"  预估 FPS: {n/t:.1f}")


def main():
    parser = argparse.ArgumentParser(description="荣浩说易 - 视频换脸工具 (CUDA版)")
    parser.add_argument("source", nargs="?", help="源人脸图片")
    parser.add_argument("target", nargs="?", help="目标视频文件")
    parser.add_argument("--output", "-o", default=None, help="输出视频路径")
    parser.add_argument("--no-audio", action="store_true", help="不保留音频")
    parser.add_argument("--cpu", action="store_true", help="强制使用 CPU")
    parser.add_argument("--skip", type=int, default=0,
                        help="跳帧间隔 (1=隔帧处理, 加快速度)")
    parser.add_argument("--benchmark", action="store_true", help="性能基准测试")

    args = parser.parse_args()

    if args.benchmark:
        benchmark()
        return

    if args.cpu:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
        use_gpu = False
    else:
        use_gpu = True

    if not args.source or not args.target:
        parser.print_help()
        return

    if not check_model():
        print("❌ 换脸模型未就位！")
        sys.exit(1)

    output = args.output or f"swap_{Path(args.target).stem}.mp4"
    process_video(args.source, args.target, output,
                  use_gpu=use_gpu, keep_audio=not args.no_audio,
                  skip_frames=args.skip)


if __name__ == "__main__":
    main()
