#!/usr/bin/env python3
"""
头条号全自动发布 v4 - 直接启动Edge + CDP连接

用法：python toutiao_publish.py 文章.md
"""
import sys, os, re, asyncio, argparse, subprocess, time, json
from pathlib import Path

IMG_DIR = "F:/风水/风水图片及视频"
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
CDP_PORT = 9222
PROFILE = "C:\\Users\\P15\\AppData\\Local\\Temp\\pw_edge_cdp"

def find_image(rel_path):
    if os.path.exists(rel_path): return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files: return os.path.join(root, fname)
    return None

def parse_md(md_path):
    text = Path(md_path).read_text(encoding='utf-8')
    lines = text.split('\n')
    title = ""
    html_parts, images = [], []
    for line in lines:
        line = line.rstrip()
        if not title and line.startswith('# '):
            title = line[2:].strip(); continue
        if not line: continue
        h = re.match(r'^#{2,3}\s+(.+)$', line)
        if h: html_parts.append(('h2', h.group(1))); continue
        img = re.match(r'^!\[(.*?)\]\(<?([^)>]+)>?\)$', line)
        if img:
            actual = find_image(img.group(2))
            if actual: images.append(actual); html_parts.append(('img', img.group(1)))
            continue
        if re.match(r'^[-*_]{3,}$', line): continue
        line = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
        html_parts.append(('p', line))
    return title, html_parts, images

def build_html(parts):
    lines = []
    for t, c in parts:
        if t == 'h2': lines.append('<h2>'+c+'</h2>')
        elif t == 'p': lines.append('<p>'+c+'</p>')
        elif t == 'img': lines.append('<p>[图：'+c+']</p>')
    return '\n'.join(lines)

def launch_edge():
    """用subprocess直接启动Edge，规避Playwright路径问题"""
    cmd = [
        EDGE,
        '--remote-debugging-port=' + str(CDP_PORT),
        '--remote-debugging-address=0.0.0.0',
        '--no-sandbox',
        '--disable-gpu',
        '--user-data-dir=' + PROFILE,
        '--no-first-run',
        '--no-default-browser-check',
        'about:blank'
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc

def wait_for_cdp(timeout=30):
    """等待CDP端口就绪"""
    import urllib.request
    for i in range(timeout):
        try:
            resp = urllib.request.urlopen('http://172.24.144.1:' + str(CDP_PORT) + '/json/version', timeout=2)
            data = json.loads(resp.read())
            return data.get('webSocketDebuggerUrl', '')
        except:
            time.sleep(1)
    return None

async def publish_article(md_path):
    from playwright.async_api import async_playwright

    title, parts, images = parse_md(md_path)
    html = build_html(parts)
    esc_html = html.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')
    esc_title = title.replace('\\', '\\\\').replace("'", "\\'")

    print("=" * 50)
    print("  " + title)
    print("  " + str(len(parts)) + " 段落 | " + str(len(images)) + " 张图")
    print("=" * 50)

    # 1. 启动Edge
    print("\n[1/6] 启动Edge...")
    kill_edge()
    time.sleep(1)
    proc = launch_edge()
    time.sleep(3)

    # 2. 等待CDP
    print("[2/6] 等待CDP...")
    ws_url = wait_for_cdp(20)
    if not ws_url:
        print("   FAIL: CDP未就绪")
        return
    print("   OK CDP已就绪")

    # 3. Playwright连接
    async with async_playwright() as p:
        print("[3/6] Playwright连接...")
        browser = await p.chromium.connect_over_cdp("http://172.24.144.1:" + str(CDP_PORT))
        contexts = browser.contexts
        ctx = contexts[0] if contexts else await browser.new_context()
        page = await ctx.new_page()
        print("   OK")

        # 4. 打开头条+登录
        print("[4/6] 打开头条号...")
        await page.goto("https://mp.toutiao.com/", wait_until="networkidle", timeout=15000)
        await page.wait_for_timeout(2000)

        logged = await page.evaluate("()=>!!document.querySelector('.user-info,.user-name,[class*=\"avatar\"],.header-user')")
        if not logged:
            print("   ⚠️  请在Edge中登录头条号，然后等待...")
            await page.wait_for_timeout(15000)
            await page.goto("https://mp.toutiao.com/", wait_until="networkidle")
            await page.wait_for_timeout(2000)
        print("   OK")

        # 5. 进发布页 + 填内容
        print("[5/6] 填写内容...")
        await page.goto("https://mp.toutiao.com/profile_v4/graphic/publish", wait_until="networkidle")
        await page.wait_for_timeout(3000)

        fill_js = """
        (function(){
            var t='""" + esc_title + """';
            var h='""" + esc_html + """';
            document.querySelectorAll('input,textarea').forEach(function(el){
                if((el.getAttribute('placeholder')||'').indexOf('标题')>=0){
                    el.value=t; el.dispatchEvent(new Event('input',{bubbles:1}));
                }
            });
            document.querySelectorAll('[contenteditable="true"],.ql-editor,.ProseMirror').forEach(function(el){
                if(el.offsetParent||el.isContentEditable){
                    el.innerHTML=h; el.dispatchEvent(new Event('input',{bubbles:1}));
                }
            });
        })();
        """
        await page.evaluate(fill_js)
        print("   OK 标题+正文已填入")

        # 6. 上传图片
        print("[6/6] 上传 " + str(len(images)) + " 张图...")
        for i, img_path in enumerate(images):
            name = Path(img_path).name
            try:
                fi = await page.query_selector('input[type="file"]')
                if fi:
                    # 转换WSL路径为Windows路径给Edge
                    win_path = img_path.replace('F:/', 'F:/').replace('C:/', 'C:/').replace('D:/', 'D:/').replace('E:/', 'E:/')
                    await fi.set_input_files(win_path)
                    print("   ["+str(i+1)+"/"+str(len(images))+"] OK "+name)
                    await page.wait_for_timeout(2500)
                else:
                    print("   ["+str(i+1)+"/"+str(len(images))+"] 手动 "+name)
            except Exception as e:
                print("   ["+str(i+1)+"/"+str(len(images))+"] ERR "+str(e)[:50])

        print("\n=== 完成 ===")
        print("请检查内容，上传图片，点击发布")
        await page.wait_for_timeout(120000)
        await browser.close()
        proc.terminate()

def kill_edge():
    try:
        subprocess.run(['powershell.exe', '-NoProfile', '-Command',
            'Get-Process msedge -EA 0 | Stop-Process -Force'], capture_output=True, timeout=10)
    except: pass

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", help="Markdown文章")
    args = parser.parse_args()
    if not args.input or not os.path.exists(args.input):
        print("用法: python toutiao_publish.py 文章.md")
        sys.exit(1)
    asyncio.run(publish_article(args.input))

if __name__ == "__main__":
    main()
