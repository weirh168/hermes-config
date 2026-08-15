#!/usr/bin/env python3
"""
文章发布包生成器 —— 一键生成影刀需要的全部文件
输出到 E:\课程\待发布\{文章名}.title / .txt / .imgs / .docx

用法: python build.py 卧室风水

流程：
1. 解析MD中的图片引用，尝试从本地图库找到
2. 找不到的图片 → 用Agnes文生图生成（每图对应段落主题）
3. 回填MD中的图片引用为Agnes生成的路径
4. md2docx.py 打包DOCX（嵌入图片）
5. 输出 .title/.txt/.imgs/.docx 四件套
"""
import sys, os, re, subprocess, json, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

KB = "E:/课程/国学风水知识库"
OUT = "E:/课程/待发布"
IMG_DIRS = ["F:/风水/风水图片及视频", "F:/风水/采集图片/ai_generated"]
GEN_DIR = "F:/风水/采集图片/ai_generated"
AGNES_SCRIPT = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/generate_image.py"

def find_md(article_name):
    """递归搜索知识库子目录中的文章"""
    result = subprocess.run(
        ['find', KB, '-name', f'{article_name}.md', '-type', 'f'],
        capture_output=True, text=True, timeout=10
    )
    for line in result.stdout.strip().split('\n'):
        if line and os.path.exists(line):
            return line
    return None

def find_image(rel_path):
    """查找图片，返回实际路径或None"""
    kb_rel = os.path.join(KB, rel_path)
    if os.path.exists(kb_rel):
        return kb_rel
    win_path = rel_path.replace('\\', '/')
    if win_path.startswith('/mnt/'):
        if os.path.exists(win_path):
            return win_path
    elif win_path.startswith('图片及视频/'):
        wsl_path = win_path.replace('图片及视频/', 'E:/课程/国学风水知识库/图片及视频/')
        if os.path.exists(wsl_path):
            return wsl_path
    for img_dir in IMG_DIRS:
        candidate = os.path.join(img_dir, os.path.basename(rel_path))
        if os.path.exists(candidate):
            return candidate
    kb_img = os.path.join(KB, "图片及视频", os.path.basename(rel_path))
    if os.path.exists(kb_img):
        return kb_img
    return None

def generate_image(prompt, style="实景", size="1K"):
    """调用 generate_image.py 生图"""
    try:
        output_path = os.path.join(GEN_DIR, f"gen_{hash(prompt) % 100000}.png")
        result = subprocess.run(
            ['python3', AGNES_SCRIPT, prompt, style, size, output_path],
            capture_output=True, text=True, timeout=180
        )
        if result.returncode == 0:
            stdout_lines = result.stdout.strip().split('\n')
            if stdout_lines:
                last_line = stdout_lines[-1]
                if 'success' in last_line.lower() or '路径' in last_line or '.png' in last_line:
                    path_match = re.search(r'(/mnt/[^\s]+\.png)', last_line)
                    if path_match:
                        generated_path = path_match.group(1)
                        if os.path.exists(generated_path):
                            return generated_path
                    if os.path.exists(output_path):
                        return output_path
        else:
            print(f"   生图失败: {result.stderr[:200]}")
            return None
    except subprocess.TimeoutExpired:
        print(f"   生图超时")
        return None
    except Exception as e:
        print(f"   生图异常: {e}")
        return None

def build(article_name):
    md_path = find_md(article_name)
    if not md_path or not os.path.exists(md_path):
        print(f"文章不存在: {article_name}.md (已搜索知识库子目录)")
        return False

    text = Path(md_path).read_text(encoding='utf-8')
    
    # 提取标题
    title = ""
    for line in text.split('\n'):
        if line.startswith('# '):
            title = line[2:].strip()
            break
    if not title:
        title = article_name

    # 收集MD中的所有图片引用
    img_refs = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', text)
    print(f"找到 {len(img_refs)} 张图片引用")

    # 并行生图
    def process_image(idx, alt, src):
        actual = find_image(src)
        if actual and os.path.exists(actual):
            return idx, alt, src, actual, True
        
        prompt = alt if alt else f"客厅风水场景 {idx}"
        print(f"   生成图 {idx+1}/{len(img_refs)}: {prompt[:40]}...")
        generated = generate_image(prompt, "实景")
        if generated and os.path.exists(generated):
            return idx, alt, src, generated, True
        return idx, alt, src, None, False

    results = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(process_image, i, alt, src) for i, (alt, src) in enumerate(img_refs)]
        for future in futures:
            try:
                results.append(future.result(timeout=85))
            except FuturesTimeoutError:
                print("   生图超时")
                results.append(None)

    results = [r for r in results if r is not None]

    # 串行补图（如果少于3张）
    if len(results) < 3:
        print(f"仅生成 {len(results)} 张图，启动补图...")
        for idx, (alt, src) in enumerate(img_refs):
            if any(r[0] == idx for r in results):
                continue
            prompt = alt if alt else f"补充风水场景 {idx}"
            generated = generate_image(prompt, "实景")
            if generated and os.path.exists(generated):
                results.append((idx, alt, src, generated, True))
                if len(results) >= 3:
                    break

    # 回填MD中的图片引用
    new_text = text
    for idx, alt, src, actual, success in results:
        if success and actual:
            rel = actual.replace(KB + '/', '')
            old_ref = f"![{alt}]({src})"
            new_ref = f"![{alt}]({rel})"
            new_text = new_text.replace(old_ref, new_ref)

    # 创建输出目录
    os.makedirs(OUT, exist_ok=True)

    # 写入MD
    md_out = os.path.join(OUT, f"{article_name}.md")
    Path(md_out).write_text(new_text, encoding='utf-8')
    print(f"MD: {md_out}")

    # 写入TXT（纯文本）
    txt_out = os.path.join(OUT, f"{article_name}.txt")
    txt_lines = []
    for line in new_text.split('\n'):
        if line.startswith('!['):
            continue
        if line.startswith('# '):
            continue
        if line.strip():
            txt_lines.append(line.strip())
    Path(txt_out).write_text('\n'.join(txt_lines), encoding='utf-8')
    print(f"TXT: {txt_out}")

    # 写入TITLE
    title_out = os.path.join(OUT, f"{article_name}.title")
    Path(title_out).write_text(title, encoding='utf-8')
    print(f"TITLE: {title_out}")

    # 写入IMGS（图片列表）
    imgs_out = os.path.join(OUT, f"{article_name}.imgs")
    img_paths = [r[3] for r in results if r[4]]
    Path(imgs_out).write_text('\n'.join(img_paths), encoding='utf-8')
    print(f"IMGS: {imgs_out} ({len(img_paths)} 张)")

    # 调用 md2docx.py 打包
    md2docx_script = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/scripts/md2docx.py"
    docx_out = os.path.join(OUT, f"{article_name}.docx")
    
    if os.path.exists(md2docx_script):
        print("打包 DOCX...")
        result = subprocess.run(
            ['python3', md2docx_script, '-o', docx_out, md_out],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0 and os.path.exists(docx_out):
            size_mb = os.path.getsize(docx_out) / 1024 / 1024
            print(f"DOCX: {docx_out} ({size_mb:.1f}MB)")
        else:
            print(f"DOCX打包输出: {result.stdout[-200:]}{result.stderr[-200:]}")
    else:
        print(f"md2docx.py 不存在，跳过DOCX打包")

    print(f"\n四件套已输出到: {OUT}")
    for f in os.listdir(OUT):
        if f.startswith(article_name):
            fp = os.path.join(OUT, f)
            print(f"   {f} ({os.path.getsize(fp)} bytes)")
    
    return True

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python build.py <文章名>")
        sys.exit(1)
    
    article_name = sys.argv[1]
    success = build(article_name)
    sys.exit(0 if success else 1)
