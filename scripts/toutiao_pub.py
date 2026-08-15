#!/usr/bin/env python3
"""
头条发布 v-final — 反爬隐身 + 视觉验证码 + 全自动发布
"""
import sys, os, re, asyncio, argparse, base64, json, urllib.request
from pathlib import Path

os.environ["LD_LIBRARY_PATH"] = os.path.expanduser("~/lib")+":"+os.environ.get("LD_LIBRARY_PATH","")
IMG_DIR = "F:/风水/风水图片及视频"
KIMI_ENV = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env"

def get_kimi_key():
    with open(KIMI_ENV) as f:
        for line in f:
            if "KIMI_CN_API_KEY" in line and not line.strip().startswith("#"):
                return line.strip().split("=",1)[1]
    return ""

async def solve_captcha(page):
    """用Kimi视觉识别验证码"""
    try:
        # 截图验证码区域
        cap = page.locator('img[src*="captcha"], img[src*="verify"], .captcha img').first
        if await cap.count() == 0:
            return None
        ss = await cap.screenshot()
        b64 = base64.b64encode(ss).decode()

        key = get_kimi_key()
        payload = {
            "model": "moonshot-v1-8k-vision-preview",
            "messages": [{"role":"user","content":[
                {"type":"image_url","image_url":{"url":f"data:image/png;base64,{b64}"}},
                {"type":"text","text":"这是一张验证码图片，只输出验证码内容，不要其他文字"}
            ]}],
            "max_tokens": 50
        }
        req = urllib.request.Request(
            "https://api.moonshot.cn/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Content-Type":"application/json","Authorization":"Bearer "+key},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read())
        code = result["choices"][0]["message"]["content"].strip()
        print(f"   Captcha solved: {code}")
        return code
    except Exception as e:
        print(f"   Captcha failed: {e}")
        return None

def find_image(rel_path):
    if os.path.exists(rel_path): return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files: return os.path.join(root, fname)
    return None

def parse_md(md_path):
    text = Path(md_path).read_text(encoding='utf-8')
    lines, title, body_lines, images = text.split('\n'), "", [], []
    for line in lines:
        line = line.rstrip()
        if not title and line.startswith('# '): title = line[2:].strip(); continue
        if not line: body_lines.append(''); continue
        h = re.match(r'^#{2,3}\s+(.+)$', line)
        if h: body_lines.append('\n【'+h.group(1)+'】\n'); continue
        img = re.match(r'^!\[(.*?)\]\(<?([^)>]+)>?\)$', line)
        if img:
            a = find_image(img.group(2))
            if a: images.append(a); body_lines.append('\n[图：'+img.group(1)+']\n')
            continue
        if re.match(r'^[-*_]{3,}$',line): continue
        line = re.sub(r'\*\*(.+?)\*\*',r'\1',line)
        body_lines.append(line)
    return title, '\n'.join(body_lines), images

async def publish(md_path):
    from playwright.async_api import async_playwright
    try:
        from playwright_stealth import stealth_async
        HAS_STEALTH = True
    except:
        HAS_STEALTH = False

    title, body, images = parse_md(md_path)

    print("="*50)
    print("  "+title)
    print("  "+str(len(images))+" imgs | Stealth: "+str(HAS_STEALTH))
    print("="*50)

    async with async_playwright() as p:
        b = await p.chromium.launch(
            headless=False,
            args=['--no-sandbox','--start-maximized',
                  '--disable-blink-features=AutomationControlled']
        )
        ctx = await b.new_context(
            viewport={"width":1280,"height":900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = await ctx.new_page()

        # Stealth mode
        if HAS_STEALTH:
            await stealth_async(page)
            print("   Stealth: ON")

        # Anti-detection JS
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.chrome = {runtime: {}};
        """)

        print("\n[1] Login - scan QR...")
        await page.goto("https://mp.toutiao.com/auth/page/login?redirect_url=%2Fprofile_v4%2Fgraphic%2Fpublish", timeout=30000)

        # Auto-solve captcha if present
        for _ in range(3):
            code = await solve_captcha(page)
            if code:
                inp = page.locator('input[placeholder*="验证码"], input.captcha').first
                if await inp.count() > 0:
                    await inp.fill(code)
                    await page.wait_for_timeout(500)
            await page.wait_for_timeout(2000)
            if 'graphic/publish' in page.url:
                break

        # Wait for login
        try:
            await page.wait_for_url("**/graphic/publish**", timeout=600000)
            print("   Logged in!")
        except:
            print("   Timeout. On publish page? Press Enter...")
            input()
        await page.wait_for_timeout(3000)

        print("[2] Title...")
        ti = page.get_by_placeholder("标题")
        if await ti.count()==0: ti = page.locator("input").first
        await ti.click(); await ti.fill(title)
        print("   OK")

        print("[3] Body (clipboard paste)...")
        await page.evaluate("(t)=>navigator.clipboard.writeText(t)", body)
        await page.wait_for_timeout(500)
        await page.locator("body").click()
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+v")
        print("   OK ("+str(len(body))+" chars)")

        print("[4] Upload "+str(len(images))+" images...")
        for i, img in enumerate(images):
            n = Path(img).name
            try:
                fi = page.locator('input[type="file"]').first
                if await fi.count()>0:
                    wp = img.replace('F:/','F:/').replace('E:/','E:/')
                    await fi.set_input_files(wp)
                    print("   ["+str(i+1)+"/"+str(len(images))+"] "+n+" OK")
                    await page.wait_for_timeout(3500)
                else:
                    print("   ["+str(i+1)+"/"+str(len(images))+"] "+n+" manual")
            except Exception as e:
                print("   ["+str(i+1)+"/"+str(len(images))+"] "+n+" ERR: "+str(e)[:50])

        print("\n=== DONE ===")
        await page.wait_for_timeout(180000)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("input",nargs="?",help="Markdown article")
    a = p.parse_args()
    if not a.input or not os.path.exists(a.input):
        print("Usage: python toutiao_pub.py article.md"); sys.exit(1)
    asyncio.run(publish(a.input))

if __name__=="__main__": main()
