#!/usr/bin/env python3
"""
公众号发布自动化（requests + cookie 直连，无需浏览器）
不再依赖 Playwright/WSL 浏览器。

工作方式：
  首次：从浏览器导出 cookies → 存文件
  之后：requests 带 cookies 直接调公众号 API

用法:
  # 首次：导出 cookies
  1. 在浏览器打开 mp.weixin.qq.com 并登录
  2. F12 → Application → Cookies → 全选导出
  3. python publish_wechat.py --import-cookies cookies.json

  # 发布
  python publish_wechat.py --publish <slug>
  python publish_wechat.py --latest
"""
import sys, os, json, re, time
import requests

PUBLISH_DIR = "E:/课程/待发布"
COOKIE_FILE = os.path.expanduser("~/.hermes/wechat_cookies.json")
TOKEN_RE = re.compile(r'token=(\d+)')
APPMSG_RE = re.compile(r'var\s+appMsgId\s*=\s*"(\d+)"')

session = None


def init_session(cookie_path=None):
    global session
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://mp.weixin.qq.com/",
    })

    if cookie_path:
        # 从文件导入 cookies
        with open(cookie_path, encoding="utf-8") as f:
            cookies = json.load(f)
        for c in cookies:
            session.cookies.set(c.get("name", c.get("Name", "")),
                                c.get("value", c.get("Value", "")))
        print(f"  🍪 已导入 {len(cookies)} 条 cookies")
    elif os.path.exists(COOKIE_FILE):
        with open(COOKIE_FILE) as f:
            cookies = json.load(f)
        # Support both flat dict {name: value} and list [{name, value}]
        if isinstance(cookies, dict):
            for k, v in cookies.items():
                session.cookies.set(k, v)
            print(f"  🍪 已加载 {len(cookies)} 条 cookies (dict格式)")
        elif isinstance(cookies, list):
            for c in cookies:
                session.cookies.set(c.get("name", c.get("Name", "")),
                                    c.get("value", c.get("Value", "")))
            print(f"  🍪 已加载 {len(cookies)} 条 cookies (list格式)")
        else:
            print("❌ 不支持的 cookies 格式")
            sys.exit(1)
    else:
        print("❌ 未找到 cookies 文件。请先通过 --import-cookies 导入")
        sys.exit(1)

    return session


def verify_login(session):
    """验证 cookies 是否有效，返回 token"""
    r = session.get("https://mp.weixin.qq.com/", timeout=15)
    m = TOKEN_RE.search(r.text)
    if not m:
        print("❌ Cookies 已过期，请重新登录导出")
        return None
    token = m.group(1)
    fakeid = "0"
    m2 = re.search(r'fakeid\s*[:=]\s*"(\d+)"', r.text)
    if m2:
        fakeid = m2.group(1)
    print(f"  ✅ 登录有效 (token={token})")
    return token


def read_article(slug):
    """读取待发布四件套"""
    base = os.path.join(PUBLISH_DIR, slug)
    title = slug
    for ext in [".title", ".txt"]:
        p = base + ext
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                title = f.read().strip()
            break

    content = ""
    txt_path = base + ".txt"
    if os.path.exists(txt_path):
        with open(txt_path, encoding="utf-8") as f:
            content = f.read().strip()

    images = []
    imgs_path = base + ".imgs"
    if os.path.exists(imgs_path):
        with open(imgs_path, encoding="utf-8") as f:
            images = [line.strip() for line in f if line.strip()]

    return title, content, images


def upload_image(session, token, img_path):
    """上传单张图片到公众号素材库，返回图片 URL"""
    if not os.path.exists(img_path):
        return None

    url = (
        f"https://mp.weixin.qq.com/cgi-bin/filetransfer?action=upload_material"
        f"&f=json&token={token}&lang=zh_CN&type=img"
    )

    with open(img_path, "rb") as f:
        files = {
            "file": (os.path.basename(img_path), f, "image/jpeg"),
        }
        r = session.post(url, files=files, timeout=30)

    try:
        data = r.json()
        if data.get("base_resp", {}).get("ret") == 0 or data.get("ret") == 0:
            img_url = data.get("url") or data.get("content") or ""
            print(f"    ✅ 上传成功")
            return img_url
        else:
            print(f"    ❌ {data}")
            return None
    except Exception as e:
        print(f"    ❌ 解析响应失败: {e}")
        return None


def create_draft(session, token, title, content_html):
    """创建图文草稿"""
    url = (
        f"https://mp.weixin.qq.com/cgi-bin/operate_appmsg?"
        f"token={token}&lang=zh_CN&f=json&sub=edit&type=10"
    )

    # 构建公众号文章 JSON
    article = {
        "title": title,
        "digest": "",
        "content": content_html,
        "need_open_comment": 1,
        "only_fans_can_comment": 0,
        "show_cover_pic": 0,
    }

    payload = {
        "requrl": f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN",
        "AppMsgId": "",
        "count": 1,
        "edit": 1,
        "Article": [article],
    }

    headers = {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
    }

    data = {"form": json.dumps(payload, ensure_ascii=False)}
    r = session.post(url, data=data, headers=headers, timeout=30)

    try:
        resp = r.json()
        if resp.get("base_resp", {}).get("ret") == 0:
            print(f"  ✅ 草稿保存成功")
            return True
        else:
            print(f"  ❌ {resp}")
            return False
    except Exception as e:
        print(f"  ❌ 保存失败: {e}")
        return False


def txt_to_article_html(text, img_urls):
    """
    纯文本 + 图片 → 公众号文章 HTML
    """
    lines = text.split("\n")
    parts = []
    img_idx = 0

    for line in lines:
        line = line.strip()
        if not line:
            parts.append("<p><br/></p>")
            continue

        # 图片标记 [图N]
        m = re.match(r'^[\[\(]图(\d+)[\]\)]', line)
        if m:
            idx = int(m.group(1)) - 1
            if 0 <= idx < len(img_urls) and img_urls[idx]:
                parts.append(
                    f'<p style="text-align:center;">'
                    f'<img src="{img_urls[idx]}" data-src="{img_urls[idx]}"/></p>'
                )
            continue

        if line.startswith("# "):
            parts.append(f"<h2>{line[2:]}</h2>")
        elif line.startswith("## "):
            parts.append(f"<h3>{line[3:]}</h3>")
        elif line.startswith("### "):
            parts.append(f"<h4>{line[4:]}</h4>")
        else:
            parts.append(f"<p style='text-indent:2em'>{line}</p>")

    return "\n".join(parts)


def find_latest_article():
    """待发布目录最新文章"""
    if not os.path.isdir(PUBLISH_DIR):
        return None
    titles = sorted(
        [f for f in os.listdir(PUBLISH_DIR) if f.endswith(".title")],
        key=lambda f: os.path.getmtime(os.path.join(PUBLISH_DIR, f)),
        reverse=True,
    )
    return os.path.splitext(titles[0])[0] if titles else None


def export_cookies_from_firefox():
    """打印如何在浏览器导出 cookies"""
    print("""
📋 导出公众号 Cookies 步骤：

1. 打开 Chrome/Edge，登录 mp.weixin.qq.com
2. F12 打开开发者工具 → Application → Cookies
3. 右键第一条 Cookie → 全选所有 → Export → 保存为 cookies.json
4. 运行: python publish_wechat.py --import-cookies cookies.json

或者用浏览器插件 "EditThisCookie" → Export → 保存为 JSON
""")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="公众号发布自动化（无浏览器版）")
    parser.add_argument("--import-cookies", type=str, help="从 JSON 文件导入 cookies")
    parser.add_argument("--publish", type=str, help="发布指定 slug 的文章")
    parser.add_argument("--latest", action="store_true", help="发布最新文章")
    parser.add_argument("--export-guide", action="store_true", help="显示 cookies 导出步骤")
    parser.add_argument("--from-clipboard", action="store_true", help="从 Windows 剪贴板导入 cookies")
    args = parser.parse_args()

    if args.export_guide or not any([args.import_cookies, args.publish, args.latest, args.from_clipboard]):
        export_cookies_from_firefox()
        return

    # 从剪贴板导入
    if args.from_clipboard:
        import subprocess
        r = subprocess.run(
            ['powershell.exe', '-command',
             '[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-Clipboard'],
            capture_output=True, timeout=10
        )
        data = r.stdout.decode('utf-8', errors='replace').strip()
        cookies = [{'name': p.split('=', 1)[0].strip(), 'value': p.split('=', 1)[1].strip()}
                   for p in data.split(';') if '=' in p]
        if len(cookies) < 5:
            print(f"❌ 剪贴板内容无效 ({len(cookies)} 条)，请先 copy(document.cookie)")
            return
        with open(COOKIE_FILE, 'w') as f:
            json.dump(cookies, f)
        print(f"✅ 已保存 {len(cookies)} 条 cookies")
        return

    # 导入 cookies
    if args.import_cookies:
        init_session(args.import_cookies)
        token = verify_login(session)
        if token:
            # 保存为默认格式
            cookies_list = [{"name": k, "value": v}
                            for k, v in session.cookies.items()]
            with open(COOKIE_FILE, "w") as f:
                json.dump(cookies_list, f)
            print(f"  💾 Cookies 已持久化到 {COOKIE_FILE}")
        return

    # 加载 cookies
    init_session()
    token = verify_login(session)
    if not token:
        print("请先运行 --import-cookies 导入有效的 cookies")
        sys.exit(1)

    # 确定 slug
    slug = args.publish
    if args.latest:
        slug = find_latest_article()
        if not slug:
            print("❌ 待发布目录无文章")
            return

    if not slug:
        print("请指定 --publish <slug> 或 --latest")
        return

    # 读文章
    title, content, images = read_article(slug)
    print(f"📄 {title}")
    print(f"   正文: {len(content)} chars, 图片: {len(images)} 张")

    # 上传图片
    img_urls = []
    if images:
        print(f"  📤 上传图片...")
        for i, img_path in enumerate(images):
            print(f"    [{i+1}/{len(images)}] {os.path.basename(img_path)}")
            url = upload_image(session, token, img_path)
            img_urls.append(url or "")
            time.sleep(0.5)

    # 生成 HTML
    html = txt_to_article_html(content, img_urls)
    print(f"  📝 HTML: {len(html)} chars")

    # 创建草稿
    if create_draft(session, token, title, html):
        print(f"\n✅ 公众号草稿创建完成。请登录 mp.weixin.qq.com 检查并发布。")
    else:
        print(f"\n❌ 创建失败")


if __name__ == "__main__":
    main()
