#!/usr/bin/env python3
"""换脸+防抖：先稳定视频，再逐帧换脸，带人脸时域平滑"""
import cv2, numpy as np, os, sys, time
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model

SRC = "/tmp/source_face.jpg"
INPUT = "/tmp/demo_stabilized.mp4"
OUTPUT = "/tmp/demo_final.mp4"
EVERY_N = 2  # 每2帧处理1帧

print("🚀 初始化...")
app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
app.prepare(ctx_id=0, det_size=(320, 320))

src_img = cv2.imread(SRC)
src_face = app.get(src_img)[0]
swapper = get_model('C:/Users/P15/.insightface/models/inswapper_128.onnx', providers=['CPUExecutionProvider'])

cap = cv2.VideoCapture(INPUT)
fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(3)), int(cap.get(4))
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

# 缓存所有人脸检测结果
print("📸 检测所有人脸位置...")
dets = []  # [(cx, cy, bbox), ...] per PROCESS_EVERY_N frame
raw_frames = []
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
for i in range(total):
    ret, frame = cap.read()
    if not ret: break
    raw_frames.append(frame)
    if i % EVERY_N == 0:
        faces = app.get(frame)
        if faces:
            main = max(faces, key=lambda f: (f.bbox[2]-f.bbox[0])*(f.bbox[3]-f.bbox[1]))
            dets.append((main, i, (main.bbox[0], main.bbox[1], main.bbox[2], main.bbox[3])))
        else:
            dets.append(None)
    if i % 200 == 0: print(f"  检测: {i}/{total}", end='\r')
print(f"\n✅ 检测完成, {sum(1 for d in dets if d)} 帧含人脸")

# 时域平滑
print("🔧 时域平滑人脸位置...")
smooth_dets = []
for i in range(total):
    det_idx = i // EVERY_N
    if det_idx < len(dets) and dets[det_idx] is not None:
        smooth_dets.append(dets[det_idx])
    else:
        # 前后帧插值
        prev, nxt = None, None
        for j in range(max(0, det_idx-15), det_idx):
            if j < len(dets) and dets[j] is not None: prev = (j, dets[j])
        for j in range(det_idx+1, min(len(dets), det_idx+15)):
            if j < len(dets) and dets[j] is not None: nxt = (j, dets[j]); break
        if prev and nxt:
            r = (det_idx - prev[0]) / (nxt[0] - prev[0])
            main, _, bb = prev[1]
            smooth_dets.append((main, i, (
                prev[1][2][0] + (nxt[1][2][0]-prev[1][2][0])*r,
                prev[1][2][1] + (nxt[1][2][1]-prev[1][2][1])*r,
                prev[1][2][2] + (nxt[1][2][2]-prev[1][2][2])*r,
                prev[1][2][3] + (nxt[1][2][3]-prev[1][2][3])*r,
            )))
        elif prev:
            smooth_dets.append(prev[1])
        else:
            smooth_dets.append(None)

# 渲染
print("🎬 渲染换脸...")
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(OUTPUT, fourcc, fps, (w, h))
start = time.time()

for i in range(total):
    frame = raw_frames[i]
    det = smooth_dets[i] if i < len(smooth_dets) else None
    if det is not None:
        main_face, _, _ = det
        try: frame = swapper.get(frame, main_face, src_face, paste_back=True)
        except: pass
    out.write(frame)
    if i % 60 == 0:
        pct = (i+1)*100//total
        print(f"  {i+1}/{total} ({pct}%)", end='\r')

cap.release(); out.release()
print(f"\n✅ 完成! {time.time()-start:.0f}s → {OUTPUT}")
