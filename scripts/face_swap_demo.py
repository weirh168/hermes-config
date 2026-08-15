#!/usr/bin/env python3
"""视频换脸Demo处理脚本 - 用源人脸替换目标视频中的人脸"""
import cv2, numpy as np, os, sys, time
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model

SRC_FACE = "/tmp/source_face.jpg"
INPUT_VIDEO = "/tmp/demo_clip.mp4"
OUTPUT_VIDEO = "/tmp/demo_swapped.mp4"
PROCESS_EVERY_N = 2  # 每2帧处理1帧，提高速度

print("🚀 初始化人脸检测器...")
app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
app.prepare(ctx_id=0, det_size=(320, 320))

print("📸 加载源人脸...")
src_img = cv2.imread(SRC_FACE)
src_faces = app.get(src_img)
if not src_faces:
    print("❌ 未检测到源人脸")
    sys.exit(1)
src_face = src_faces[0]

print("🔄 加载换脸模型...")
swapper = get_model('C:/Users/P15/.insightface/models/inswapper_128.onnx', providers=['CPUExecutionProvider'])

print("🎬 打开视频...")
cap = cv2.VideoCapture(INPUT_VIDEO)
fps = cap.get(cv2.CAP_PROP_FPS)
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(OUTPUT_VIDEO, fourcc, fps, (w, h))

frame_idx = 0
processed = 0
start_time = time.time()
last_face = None

while True:
    ret, frame = cap.read()
    if not ret: break
    
    if frame_idx % PROCESS_EVERY_N == 0:
        faces = app.get(frame)
        if faces:
            # 取最大的人脸（主讲人）
            main_face = max(faces, key=lambda f: (f.bbox[2]-f.bbox[0])*(f.bbox[3]-f.bbox[1]))
            frame = swapper.get(frame, main_face, src_face, paste_back=True)
            last_face = main_face
            processed += 1
        elif last_face:
            # 如果当前帧没检测到人脸但前一帧有，用前一帧的位置尝试
            pass
    
    out.write(frame)
    frame_idx += 1
    
    if frame_idx % 30 == 0:
        elapsed = time.time() - start_time
        pct = frame_idx * 100 // total
        rate = frame_idx / elapsed if elapsed > 0 else 0
        eta = (total - frame_idx) / rate if rate > 0 else 0
        print(f"  {frame_idx}/{total} ({pct}%) | {rate:.1f}帧/秒 | ETA: {eta:.0f}s", end='\r')

cap.release()
out.release()
elapsed = time.time() - start_time
print(f"\n✅ 完成！处理 {processed} 帧, 耗时 {elapsed:.0f}s")
print(f"   输出: {OUTPUT_VIDEO}")
