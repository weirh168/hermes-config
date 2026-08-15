#!/usr/bin/env python3
"""
微信文章一键提取工具

用法:
  python wechat_article_fetch.py <公众号文章URL>
  python wechat_article_fetch.py <URL> --output-dir E:/课程/其他目录

功能:
  1. 读取微信 cookies 自动登录
  2. 下载文章 HTML + 提取正文
  3. 下载所有配图到本地
  4. 保存原文 Markdown 到知识库
"""

import os, sys, re, json, html as html_mod, urllib.request, time, subprocess
from datetime import datetime
from pathlib import Path

# ─── 配置 ───
COOKIE_FILE = os.path.expanduser("~/.hermes/.wechat_cookies.json")
KB_DIR = "E:/课程/国学风水知识库"
IMG_DIR = os.path.join(KB_DIR, "images")
COLLECT_DIR = os.path.join(KB_DIR, "公众号收集")
INDEX_FILE = os.path.join(COLLECT_DIR, "文章索引.json")

HEADERS = [
    "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "-H", "Accept-Language: zh-CN,zh;q=0.9,en;q=0.5",
]


def log(msg):
    print(f"  {msg}", file=sys.stderr)


def load_cookies():
    """读取微信 cookies"""
    if not os.path.exists(COOKIE_FILE):
        print("❌ cookies 文件不存在:", COOKIE_FILE)
        print("请先运行 python get_wechat_cookies.py 提取 cookies")
        sys.exit(1)
    
    with open(COOKIE_FILE, encoding="utf-8") as f:
        cookies = json.load(f)
    
    # 转成 cookie 字符串
    parts = []
    for k, v in cookies.items():
        if k.startswith("_") or not v:
            continue
        parts.append(f"{k}={v}")
    
    cookie_str = "; ".join(parts)
    log(f"✅ 读取 cookies: {len(parts)} 项")
    return cookie_str


def fetch_article(url, cookie_str, retries=3):
    """下载文章 HTML"""
    cmd = ["curl", "-sL", "--connect-timeout", "15", "--max-time", "30"]
    for h in HEADERS:
        cmd.append(h)
    cmd.extend(["-H", f"Cookie: {cookie_str}"])
    cmd.append(url)
    
    for attempt in range(retries):
        log(f"📥 下载文章... (第{attempt+1}次)")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
        
        html = result.stdout
        if len(html) > 10000 and "js_content" in html:
            log(f"✅ 下载成功 ({len(html)} bytes)")
            return html
        
        if attempt < retries - 1:
            wait = (attempt + 1) * 3
            log(f"⏳ 内容不完整，{wait}秒后重试...")
            time.sleep(wait)
    
    print("❌ 下载失败：文章内容不完整")
    print("可能原因：cookies 过期，请重新提取")
    sys.exit(1)


def parse_article(html):
    """解析 HTML，提取标题、正文、作者、图片"""
    result = {}
    
    # 标题
    m = re.search(r"""var msg_title\s*=\s*['"]([^'"]+)['"]""", html)
    result["title"] = html_mod.unescape(m.group(1)) if m else "未知标题"
    
    # 作者/公众号名
    m = re.search(r"""var nickname\s*=\s*htmlDecode\(["']([^"']+)["']\)""", html)
    if not m:
        m = re.search(r"""var nickname\s*=\s*["']([^"']+)["']""", html)
    result["author"] = html_mod.unescape(m.group(1)) if m else ""
    
    # 发布时间
    m = re.search(r'var ct = "(\d+)"', html)
    if m:
        ts = int(m.group(1))
        result["date"] = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    else:
        result["date"] = datetime.now().strftime("%Y-%m-%d")
    
    # 正文 - 先定位到 js_content 的标签，再提取内容
    tag_m = re.search(r'<div[^>]*id=["\']js_content["\'][^>]*>', html)
    if not tag_m:
        idx = html.find("js_content")
        if idx < 0:
            idx = html.find("rich_media_content")
        if idx < 0:
            print("❌ 未找到文章内容区")
            sys.exit(1)
        content_section = html[idx:]
    else:
        content_section = html[tag_m.end():]
    
    # 提取纯文本（粗略）
    text = content_section
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'</p>', '\n\n', text)
    text = re.sub(r'</div>', '\n', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = html_mod.unescape(text)
    text = re.sub(r'&nbsp;', ' ', text)
    text = re.sub(r'\n{4,}', '\n\n\n', text)
    text = text.strip()
    result["text"] = text
    
    # 图片
    imgs = []
    for m in re.finditer(r'data-src=["\']([^"\']+)["\']', content_section):
        url = m.group(1)
        if "mmbiz" in url or "qpic" in url:
            if url not in imgs:
                imgs.append(url)
    
    # 如果 data-src 没找到，试试 src
    if not imgs:
        for m in re.finditer(r'src=["\']([^"\']+\.(?:png|jpg|jpeg|gif|webp))["\']', content_section):
            url = m.group(1)
            if url not in imgs:
                imgs.append(url)
    
    result["images"] = imgs
    result["image_count"] = len(imgs)
    
    return result


def download_images(imgs, img_dir, cookie_str):
    """下载配图"""
    os.makedirs(img_dir, exist_ok=True)
    downloaded = []
    
    headers_list = [
        "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "-H", "Referer: https://mp.weixin.qq.com/",
        "-H", f"Cookie: {cookie_str}",
    ]
    
    for i, url in enumerate(imgs):
        # 确定扩展名
        ext = "png"
        if "wx_fmt=jpg" in url or ".jpg" in url:
            ext = "jpg"
        elif "wx_fmt=gif" in url:
            ext = "gif"
        elif "wx_fmt=webp" in url:
            ext = "webp"
        
        fname = f"img_{i+1}.{ext}"
        fpath = os.path.join(img_dir, fname)
        
        cmd = ["curl", "-sL", "--connect-timeout", "10", "--max-time", "20"] + headers_list + ["-o", fpath, url]
        
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=25)
            if os.path.getsize(fpath) > 1000:
                size_kb = os.path.getsize(fpath) / 1024
                log(f"  [{i+1}] ✅ {fname} ({size_kb:.0f}KB)")
                downloaded.append(fname)
            else:
                log(f"  [{i+1}] ⚠️ {fname} 太小 ({os.path.getsize(fpath)} bytes)")
                downloaded.append(fname)  # 还是保留
        except Exception as e:
            log(f"  [{i+1}] ❌ {fname}: {str(e)[:40]}")
    
    return downloaded


def save_article(result, img_dir, downloaded_imgs, out_dir):
    """保存原文 Markdown"""
    os.makedirs(out_dir, exist_ok=True)
    
    safe_title = re.sub(r'[\\/:*?"<>|]', '_', result["title"])[:50]
    fpath = os.path.join(out_dir, f"{safe_title}.md")
    
    lines = [
        f"# {result['title']}\n",
        f"> 作者: {result['author']}",
        f"> 日期: {result['date']}",
        f"> 图片: {result['image_count']} 张",
        f"> 提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "---\n",
    ]
    
    # 正文
    text = result["text"]
    # 把正文分段
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    for p in paras:
        lines.append(p)
        lines.append("")
    
    # 图片列表
    if downloaded_imgs:
        lines.append("---")
        lines.append("## 配图\n")
        for fname in downloaded_imgs:
            rel = os.path.relpath(os.path.join(img_dir, fname), KB_DIR)
            lines.append(f"![{fname}]({rel})")
    
    with open(fpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    return fpath


def update_index(result, fpath, img_dir, url):
    """更新文章索引，防止重复处理"""
    os.makedirs(COLLECT_DIR, exist_ok=True)
    
    index = []
    if os.path.exists(INDEX_FILE) and os.path.getsize(INDEX_FILE) > 2:
        with open(INDEX_FILE, encoding="utf-8") as f:
            try:
                data = json.load(f)
                if isinstance(data, list):
                    index = data
                elif isinstance(data, dict) and data:
                    # 尝试恢复：可能是旧格式
                    index = [v for v in data.values() if isinstance(v, dict)]
                # 其他情况保持空列表
            except:
                index = []
    
    # 检查是否已存在
    for entry in index:
        if isinstance(entry, dict) and entry.get("url") == url:
            log(f"⚠️ 文章已收录: {entry['title']}")
            return
    
    entry = {
        "url": url,
        "title": result["title"],
        "author": result["author"],
        "date": result["date"],
        "file": fpath,
        "image_dir": img_dir,
        "image_count": result["image_count"],
        "extracted_at": datetime.now().isoformat(),
    }
    index.append(entry)
    
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    
    log(f"✅ 已更新文章索引 ({len(index)} 篇)")


def main():
    if len(sys.argv) < 2:
        print("用法: python wechat_article_fetch.py <公众号文章URL>")
        print("  python wechat_article_fetch.py <URL> --output-dir <目录>")
        sys.exit(1)
    
    url = sys.argv[1]
    
    # 自定义输出目录
    out_dir = COLLECT_DIR
    if "--output-dir" in sys.argv:
        idx = sys.argv.index("--output-dir")
        if idx + 1 < len(sys.argv):
            out_dir = sys.argv[idx + 1]
    
    print(f"\n🔍 提取文章: {url}")
    print(f"📂 输出目录: {out_dir}")
    print()
    
    # 1. 加载 cookies
    cookie_str = load_cookies()
    
    # 2. 下载 HTML
    html = fetch_article(url, cookie_str)
    
    # 3. 解析
    result = parse_article(html)
    print(f"\n📄 {result['title']}")
    print(f"   作者: {result['author']}")
    print(f"   日期: {result['date']}")
    print(f"   图片: {result['image_count']} 张")
    print(f"   正文: {len(result['text'])} 字")
    
    # 4. 下载图片
    safe_name = re.sub(r'[\\/:*?"<>|]', '_', result["title"])[:30]
    img_dir = os.path.join(IMG_DIR, f"{safe_name}_原图")
    
    if result["images"]:
        print(f"\n📷 下载配图 ({result['image_count']} 张)...")
        downloaded = download_images(result["images"], img_dir, cookie_str)
    else:
        downloaded = []
        print("\n📷 无配图")
    
    # 5. 保存原文
    print(f"\n💾 保存原文...")
    fpath = save_article(result, img_dir, downloaded, out_dir)
    print(f"   ✅ {fpath}")
    
    # 6. 更新索引
    update_index(result, fpath, img_dir, url)
    
    # 7. 输出结果摘要
    print(f"\n{'='*40}")
    print(f"✅ 提取完成")
    print(f"   原文: {fpath}")
    if downloaded:
        print(f"   配图: {img_dir}/ ({len(downloaded)} 张)")
    print(f"   文章索引: {INDEX_FILE} ({os.path.getsize(INDEX_FILE)//1024 if os.path.exists(INDEX_FILE) else 0}KB)")


if __name__ == "__main__":
    main()
