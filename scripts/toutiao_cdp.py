#!/usr/bin/env python3
"""
头条号自动发布 v3（Chrome CDP 方案）

前置（只需一次）：
  Windows cmd 中运行：
  "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222

  在打开的Chrome中访问 mp.toutiao.com 并登录

用法:
  python toutiao_cdp.py 文章.md
  python toutiao_cdp.py --setup
"""
import sys, os, re, asyncio, argparse
from pathlib import Path

IMG_DIR = "F:/风水/风水图片及视频"
EXECUTABLE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
CDP_URL = None  # 直接启动Windows Edge，不用CDP

def find_image(rel_path):
    if os.path.exists(rel_path):
        return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files:
            return os.path.join(root, fname)
    return None

def parse_md(md_path):
    text = Path(md_path).read_text(encoding='utf-8')
    lines = text.split('\n')
    title = ""
    html_parts = []
    images = []

    for line in lines:
        line = line.rstrip()
        if not title and line.startswith('# '):
            title = line[2:].strip()
            continue
        if not line:
            continue
        h = re.match(r'^#{2,3}\s+(.+)$', line)
        if h:
            html_parts.append(('h2', h.group(1)))
            continue
        img = re.match(r'^!\[(.*?)\]\(<?([^)>]+)>?\)$', line)
        if img:
            actual = find_image(img.group(2))
            if actual:
                images.append(actual)
                html_parts.append(('image', img.group(1)))
            continue
        if re.match(r'^[-*_]{3,}$', line):
            continue
        line = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
        html_parts.append(('p', line))

    return title, html_parts, images

def build_html(parts):
    lines = []
    for t, text in parts:
        if t == 'h2':
            lines.append('<h2>' + text + '</h2>')
        elif t == 'p':
            lines.append('<p>' + text + '</p>')
        elif t == 'image':
            lines.append('<p><em>[图：' + text + ']</em></p>')
    return '\n'.join(lines)

def jsescape(s):
    return s.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')

async def publish_via_cdp(md_path, draft=False):
    from playwright.async_api import async_playwright

    title, parts, images = parse_md(md_path)
    content_html = build_html(parts)
    esc_html = jsescape(content_html)
    esc_title = jsescape(title)

    print("=" * 50)
    print("  " + title)
    print("  " + str(len(parts)) + " 段落 | " + str(len(images)) + " 张图")
    print("=" * 50)

    async with async_playwright() as p:
        # 启动Windows Edge
        print("[1/5] 启动Edge浏览器...")
        try:
            browser = await p.chromium.launch(
                executable_path=EXECUTABLE,
                headless=False,
                args=['--no-sandbox', '--disable-gpu']
            )
            context = await browser.new_context(
                viewport={"width": 1280, "height": 900},
                locale="zh-CN"
            )
            page = await context.new_page()
            print("   OK Edge已启动")
        except Exception as e:
            print("   FAIL: " + str(e)[:200])
            return

        # 检查登录
        print("[2/5] 检查登录...")
        await page.goto("https://mp.toutiao.com/", wait_until="networkidle", timeout=15000)
        await page.wait_for_timeout(3000)

        logged_in = await page.evaluate("""() => {
            return !!document.querySelector('.user-info, .user-name, [class*="avatar"], .header-user');
        }""")

        if not logged_in:
            print("   ⚠️  请在Edge窗口中手动登录 mp.toutiao.com")
            print("   登录完成后等待10秒自动继续...")
            await page.wait_for_timeout(10000)  # 给用户10秒登录
            await page.goto("https://mp.toutiao.com/", wait_until="networkidle")
            await page.wait_for_timeout(2000)
        print("   OK")

        # 进入发布页
        print("[3/5] 进入发布页...")
        await page.goto("https://mp.toutiao.com/profile_v4/graphic/publish", wait_until="networkidle")
        await page.wait_for_timeout(3000)

        # 填标题和正文
        print("[4/5] 填写内容...")

        fill_js = """
        (function() {
            var title = '""" + esc_title + """';
            var html = '""" + esc_html + """';

            // 填标题
            var inputs = document.querySelectorAll('input, textarea');
            for (var i = 0; i < inputs.length; i++) {
                var ph = inputs[i].getAttribute('placeholder') || '';
                if (ph.indexOf('标题') >= 0) {
                    inputs[i].value = title;
                    inputs[i].dispatchEvent(new Event('input', {bubbles: true}));
                    console.log('标题OK');
                }
            }

            // 填正文
            var eds = document.querySelectorAll('[contenteditable="true"], .ql-editor, .ProseMirror, [role="textbox"]');
            for (var j = 0; j < eds.length; j++) {
                if (eds[j].offsetParent || eds[j].isContentEditable) {
                    eds[j].innerHTML = html;
                    eds[j].dispatchEvent(new Event('input', {bubbles: true}));
                    console.log('正文OK');
                    break;
                }
            }
        })();
        """
        await page.evaluate(fill_js)
        print("   OK 内容已填入")

        # 上传图片
        print("[5/5] 上传 " + str(len(images)) + " 张图片...")
        for i, img_path in enumerate(images):
            name = Path(img_path).name
            try:
                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(img_path)
                    print("   [" + str(i+1) + "/" + str(len(images)) + "] " + name + " OK")
                    await page.wait_for_timeout(2500)
                else:
                    print("   [" + str(i+1) + "/" + str(len(images)) + "] " + name + " (手动)")
            except Exception as e:
                print("   [" + str(i+1) + "/" + str(len(images)) + "] " + name + " ERR: " + str(e)[:50])

        print("\n=== 完成 ===")
        print("请检查内容，上传图片，点击发布。")
        print("浏览器60秒后自动关闭...")
        await page.wait_for_timeout(60000)
        await context.close()

def show_setup():
    print("""
=== Chrome CDP 启动 ===

在 Windows 上 Win+R 或 cmd 中运行：

  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222

然后：
  1. 在 Chrome 中打开 mp.toutiao.com
  2. 登录头条号
  3. 运行: python toutiao_cdp.py 文章.md
""")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", help="Markdown文章")
    parser.add_argument("--setup", action="store_true", help="显示启动命令")
    parser.add_argument("--draft", action="store_true", help="存草稿")
    args = parser.parse_args()

    if args.setup or not args.input:
        show_setup()
        return

    if not os.path.exists(args.input):
        print("文件不存在: " + args.input)
        sys.exit(1)

    asyncio.run(publish_via_cdp(args.input, args.draft))

if __name__ == "__main__":
    main()
