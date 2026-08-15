#!/usr/bin/env python3
"""
头条号全自动发布 v5 - 含图片上传
python toutiao_final.py 文章.md
"""
import sys, os, re, asyncio, argparse
from pathlib import Path

IMG_DIR = "F:/风水/风水图片及视频"
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"

def find_image(rel_path):
    if os.path.exists(rel_path): return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files: return os.path.join(root, fname)
    return None

def wsl_to_win(path):
    return path.replace('C:/', 'C:/').replace('D:/', 'D:/').replace('E:/', 'E:/').replace('F:/', 'F:/')

def parse_md(md_path):
    text = Path(md_path).read_text(encoding='utf-8')
    lines = text.split('\n')
    title = ""
    html_parts = []
    images = []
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

async def publish(md_path):
    from playwright.async_api import async_playwright

    title, parts, images = parse_md(md_path)

    html_lines = []
    for t, c in parts:
        if t == 'h2': html_lines.append('<h2>' + c + '</h2>')
        elif t == 'p': html_lines.append('<p>' + c + '</p>')
        elif t == 'img': html_lines.append('<p>[PIC:' + c + ']</p>')
    body_html = '\n'.join(html_lines)

    print("=" * 50)
    print("  " + title)
    print("  " + str(len(parts)) + " parts | " + str(len(images)) + " images")
    print("=" * 50)

    async with async_playwright() as p:
        print("\n[1/4] Launching Edge...")
        browser = await p.chromium.launch(
            executable_path=EDGE,
            headless=False,
            args=['--no-sandbox', '--disable-gpu']
        )
        ctx = browser.contexts[0]
        page = await ctx.new_page()
        print("   OK")

        print("[2/4] Opening Toutiao...")
        await page.goto("https://mp.toutiao.com/", wait_until="networkidle", timeout=15000)
        await page.wait_for_timeout(2000)

        logged = await page.evaluate("()=>!!document.querySelector('.user-info,.user-name,[class*=\"avatar\"],.header-user')")
        if not logged:
            print("   Login required - waiting 20s...")
            print("   (Login in the Edge window now)")
            await page.wait_for_timeout(20000)
        print("   OK")

        print("[3/4] Filling content...")
        await page.goto("https://mp.toutiao.com/profile_v4/graphic/publish", wait_until="networkidle")
        await page.wait_for_timeout(3000)

        # Fill title
        title_esc = title.replace("'", "\\'")
        await page.evaluate("""
            (function(){
                var t='""" + title_esc + """';
                var ins=document.querySelectorAll('input,textarea');
                for(var i=0;i<ins.length;i++){
                    if((ins[i].getAttribute('placeholder')||'').indexOf('标题')>=0){
                        ins[i].value=t;
                        ins[i].dispatchEvent(new Event('input',{bubbles:true}));
                    }
                }
            })();
        """)

        # Fill body
        body_esc = body_html.replace("'", "\\'").replace('\n', '\\n')
        await page.evaluate("""
            (function(){
                var h='""" + body_esc + """';
                var eds=document.querySelectorAll('[contenteditable="true"],.ql-editor,.ProseMirror,[role="textbox"]');
                for(var j=0;j<eds.length;j++){
                    if(eds[j].offsetParent||eds[j].isContentEditable){
                        eds[j].innerHTML=h;
                        eds[j].dispatchEvent(new Event('input',{bubbles:true}));
                    }
                }
            })();
        """)
        print("   Title+Body filled")

        # Upload images
        print("[4/4] Uploading " + str(len(images)) + " images...")
        for i, img in enumerate(images):
            name = Path(img).name
            win_path = wsl_to_win(img)
            try:
                fi = await page.query_selector('input[type="file"]')
                if fi:
                    await fi.set_input_files(win_path)
                    print("   [" + str(i+1) + "/" + str(len(images)) + "] " + name + " OK")
                    await page.wait_for_timeout(3000)
                else:
                    print("   [" + str(i+1) + "/" + str(len(images)) + "] " + name + " (no file input found)")
            except Exception as e:
                print("   [" + str(i+1) + "/" + str(len(images)) + "] " + name + " ERR: " + str(e)[:80])

        print("\n=== DONE ===")
        print("Review and click Publish in the Edge window.")
        print("Browser stays open 60s...")
        await page.wait_for_timeout(60000)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", help="Markdown article")
    args = parser.parse_args()
    if not args.input or not os.path.exists(args.input):
        print("Usage: python toutiao_final.py article.md")
        sys.exit(1)
    asyncio.run(publish(args.input))

if __name__ == "__main__":
    main()
