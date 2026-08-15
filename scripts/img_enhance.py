#!/usr/bin/env python3
"""
图片增强工具 v2：高精度去水印/文字 + 边缘融合修复 + 清晰度增强
用法：
  python img_enhance.py <图片路径>
  python img_enhance.py <图片路径> --scale 2
  python img_enhance.py <图片路径> --watermark-only --scale 2
  python img_enhance.py <图片路径> --mode precise    # 精确模式（更慢但更准）
"""
import cv2, base64, json, urllib.request, os, sys, argparse, re
import numpy as np
from pathlib import Path

ENV_PATH = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"

def get_kimi_key():
    with open(ENV_PATH) as f:
        for line in f:
            if "KIMI_CN_API_KEY" in line and not line.strip().startswith("#"):
                return line.strip().split("=", 1)[1]
    raise RuntimeError("未找到 KIMI_CN_API_KEY")

def kimi_detect_v2(img_path, precise=False):
    """
    v2: 用Kimi视觉识别水印/文字区域，返回百分比坐标
    精确模式：分区域扫描 + 要求返回百分比坐标
    """
    img = cv2.imread(img_path)
    if img is None:
        return []
    h, w = img.shape[:2]

    # 压缩发送
    scale = 1.0
    if os.path.getsize(img_path) > 3 * 1024 * 1024 and max(h, w) > 1200:
        scale = 1200 / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)))

    _, buf = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    img_b64 = base64.b64encode(buf).decode()

    if precise:
        prompt = f"""你是专业图片处理专家。仔细扫描这张图片（尺寸:{w}×{h}），找出所有需要去除的元素：
1. 水印（半透明LOGO、版权标记、公众号名称等）
2. 不需要的文字（日期标注、网址、广告语等）

用JSON数组返回（只要JSON），每个元素：
{{"类型":"水印"或"文字","描述":"具体内容","x%":左侧百分比,"y%":顶部百分比,"w%":宽度百分比,"h%":高度百分比,"遮挡程度":"严重"或"轻微"}}

要求：
- 坐标用百分比(0-100)，精确到整数
- 不要遗漏任何水印和文字
- 每处独立一条记录
- 去重：同一区域只报一次"""
    else:
        prompt = f"""分析这张图片（{w}×{h}），找出所有水印和多余文字。返回JSON数组：
[{{"类型":"水印"或"文字","描述":"内容","x%":左边界百分比,"y%":上边界百分比,"w%":宽度百分比,"h%":高度百分比,"遮挡程度":"严重/轻微"}}]
只返回JSON，坐标用百分比(0-100)。"""

    payload = {
        "model": "moonshot-v1-8k-vision-preview",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                {"type": "text", "text": prompt}
            ]
        }],
        "max_tokens": 800
    }

    key = get_kimi_key()
    req = urllib.request.Request(
        "https://api.moonshot.cn/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
    content = result["choices"][0]["message"]["content"].strip()

    # 解析
    if content.startswith("```"):
        content = re.sub(r'^```\w*\n', '', content)
        content = re.sub(r'\n```$', '', content)
    try:
        marks = json.loads(content)
        if isinstance(marks, dict):
            marks = [marks]
    except json.JSONDecodeError:
        match = re.search(r'\[.*\]', content, re.DOTALL)
        if match:
            try:
                marks = json.loads(match.group())
            except:
                return []
        else:
            return []

    # 转换为像素坐标
    result_marks = []
    for m in marks:
        px = int(m.get("x%", 0) / 100 * w)
        py = int(m.get("y%", 0) / 100 * w / w * h)  # fix
        pw = int(m.get("w%", 20) / 100 * w)
        ph = int(m.get("h%", 10) / 100 * h)

        # 用百分比直接算
        px = int(m.get("x%", 0) * w / 100)
        py = int(m.get("y%", 0) * h / 100)
        pw = int(m.get("w%", 15) * w / 100)
        ph = int(m.get("h%", 8) * h / 100)

        result_marks.append({
            "类型": m.get("类型", "文字"),
            "描述": m.get("描述", ""),
            "x1": max(0, px),
            "y1": max(0, py),
            "x2": min(w, px + pw),
            "y2": min(h, py + ph),
            "遮挡程度": m.get("遮挡程度", "轻微")
        })
    return result_marks

def smart_inpaint(img, x1, y1, x2, y2, severity="轻微"):
    """
    智能修复：根据遮挡程度选择策略
    - 严重：多次渐进式修复 + 大半径
    - 轻微：单次中等半径修复
    所有模式都加边缘羽化
    """
    h, w = img.shape[:2]

    # 扩展安全边距
    margin = 8 if severity == "严重" else 4
    x1s = max(0, x1 - margin)
    y1s = max(0, y1 - margin)
    x2s = min(w, x2 + margin)
    y2s = min(h, y2 + margin)

    # 创建带羽化边缘的掩码
    mask = np.zeros((h, w), dtype=np.uint8)
    mask[y1s:y2s, x1s:x2s] = 255

    # 高斯模糊掩码边缘（羽化过渡）
    mask = cv2.GaussianBlur(mask, (9, 9), 3)
    mask = (mask > 30).astype(np.uint8) * 255

    if severity == "严重":
        # 三次渐进式修复：粗→细→精
        result = img.copy()
        for radius, blur in [(15, 3), (8, 2), (3, 1)]:
            # 每次缩小处理区域
            shrink = (15 - radius) // 2
            sub_x1 = max(0, x1s - shrink)
            sub_y1 = max(0, y1s - shrink)
            sub_x2 = min(w, x2s + shrink)
            sub_y2 = min(h, y2s + shrink)

            sub_img = result[sub_y1:sub_y2, sub_x1:sub_x2]
            sub_mask = mask[sub_y1:sub_y2, sub_x1:sub_x2]

            if sub_img.size == 0 or sub_mask.size == 0:
                continue

            repaired = cv2.inpaint(sub_img, sub_mask, radius, cv2.INPAINT_TELEA)
            result[sub_y1:sub_y2, sub_x1:sub_x2] = repaired
        return result
    else:
        # 轻微：混合TELEA+NS取平均
        telea = cv2.inpaint(img, mask, 5, cv2.INPAINT_TELEA)
        ns = cv2.inpaint(img, mask, 5, cv2.INPAINT_NS)
        blended = cv2.addWeighted(telea, 0.6, ns, 0.4, 0)
        return blended

def edge_blend(img, x1, y1, x2, y2, blend_width=15):
    """修复区域边缘与周围环境融合"""
    h, w = img.shape[:2]
    # 提取修复区域及周边
    bx1 = max(0, x1 - blend_width)
    by1 = max(0, y1 - blend_width)
    bx2 = min(w, x2 + blend_width)
    by2 = min(h, y2 + blend_width)

    roi = img[by1:by2, bx1:bx2].copy()
    if roi.size == 0:
        return img

    # 创建权重渐变
    weight = np.ones((by2 - by1, bx2 - bx1), dtype=np.float32)

    # 对修复区域内部降低权重（让周边像素参与混合）
    inner_x1 = x1 - bx1 + blend_width
    inner_y1 = y1 - by1 + blend_width
    inner_x2 = x2 - bx1 + blend_width
    inner_y2 = y2 - by1 + blend_width

    inner_x1 = max(0, inner_x1)
    inner_y1 = max(0, inner_y1)
    inner_x2 = min(weight.shape[1], inner_x2)
    inner_y2 = min(weight.shape[0], inner_y2)

    # 高斯模糊核做渐变
    kernel_size = min(blend_width * 2 + 1, 31)
    grad_weight = cv2.GaussianBlur(weight, (kernel_size, kernel_size), blend_width / 2)
    grad_weight = grad_weight / grad_weight.max()

    # 混合
    for c in range(3):
        roi[:, :, c] = (roi[:, :, c] * grad_weight).astype(np.uint8)

    img[by1:by2, bx1:bx2] = roi
    return img

def upscale_image(img, scale=2):
    h, w = img.shape[:2]
    return cv2.resize(img, (w * scale, h * scale), interpolation=cv2.INTER_LANCZOS4)

def enhance_sharpness(img, amount=1.0):
    kernel = np.array([[-1, -1, -1],
                       [-1,  9, -1],
                       [-1, -1, -1]]) * amount
    sharpened = cv2.filter2D(img, -1, kernel)
    # 限制锐化防止过曝
    return np.clip(sharpened, 0, 255).astype(np.uint8)

def enhance_contrast(img, clip_limit=2.0):
    """CLAHE 自适应对比度增强"""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    l = clahe.apply(l)
    lab = cv2.merge([l, a, b])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

def main():
    parser = argparse.ArgumentParser(description="图片增强 v2：高精度去水印/文字 + 修复")
    parser.add_argument("input", help="输入图片路径")
    parser.add_argument("--scale", type=int, default=0, help="放大倍数（1-4）")
    parser.add_argument("--no-remove", action="store_true", help="跳过水印/文字去除")
    parser.add_argument("--watermark-only", action="store_true", help="只去水印，保留内容文字")
    parser.add_argument("--mode", choices=["fast", "precise"], default="fast",
                        help="fast=快速模式 precise=精确模式（更慢更准）")
    parser.add_argument("--sharpen", type=float, default=0, help="锐化强度（0.5-2.0）")
    parser.add_argument("--contrast", action="store_true", help="自适应对比度增强")
    parser.add_argument("--output", help="输出路径")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"❌ 文件不存在: {args.input}")
        sys.exit(1)

    in_path = Path(args.input)
    if not args.output:
        args.output = str(in_path.parent / f"{in_path.stem}_enhanced{in_path.suffix}")

    print(f"📷 输入: {args.input}")
    img = cv2.imread(args.input)
    if img is None:
        print(f"❌ 无法读取图片")
        sys.exit(1)
    h, w = img.shape[:2]
    print(f"   尺寸: {w}×{h}  |  模式: {args.mode}")

    # Step 1: 检测+修复
    if not args.no_remove:
        print(f"🔍 {'精确' if args.mode == 'precise' else '快速'}扫描中...")
        try:
            marks = kimi_detect_v2(args.input, precise=(args.mode == "precise"))
            if marks:
                removed_count = 0
                for i, m in enumerate(marks):
                    t = m["类型"]
                    desc = m["描述"]
                    sev = m["遮挡程度"]

                    if args.watermark_only and t != "水印":
                        print(f"   ⏭ [{i+1}/{len(marks)}] {t} \"{desc}\" (保留)")
                        continue

                    x1, y1, x2, y2 = m["x1"], m["y1"], m["x2"], m["y2"]
                    area_pct = round((x2 - x1) * (y2 - y1) / (w * h) * 100, 1)
                    print(f"   🎯 [{i+1}/{len(marks)}] {t} \"{desc}\" ({area_pct}%面积, {sev})")

                    img = smart_inpaint(img, x1, y1, x2, y2, sev)
                    img = edge_blend(img, x1, y1, x2, y2)
                    removed_count += 1

                print(f"   ✅ 修复 {removed_count} 处")
            else:
                print("   ℹ️  未检测到水印或文字")
        except Exception as e:
            print(f"   ⚠️  检测失败: {e}")

    # Step 2: 放大
    if args.scale and args.scale > 1:
        print(f"📐 Lanczos {args.scale}× 放大...")
        img = upscale_image(img, args.scale)
        print(f"   新尺寸: {img.shape[1]}×{img.shape[0]}")

    # Step 3: 对比度增强
    if args.contrast:
        print("🎨 CLAHE 对比度增强...")
        img = enhance_contrast(img)

    # Step 4: 锐化
    if args.sharpen > 0:
        print(f"✨ 锐化 {args.sharpen}...")
        img = enhance_sharpness(img, args.sharpen)

    cv2.imwrite(args.output, img)
    out_size = os.path.getsize(args.output) / (1024 * 1024)
    print(f"💾 输出: {args.output} ({out_size:.1f}MB)")

if __name__ == "__main__":
    main()
