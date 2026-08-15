#!/usr/bin/env python3
"""头条全自动发布 - 基于Playwright MCP结构化快照"""
import subprocess, json, time, select, os, sys, re
from pathlib import Path

os.environ["LD_LIBRARY_PATH"] = os.path.expanduser("~/lib") + ":" + os.environ.get("LD_LIBRARY_PATH","")
CHROMIUM = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/.cache/ms-playwright/chromium-1223/chrome-linux64/chrome"
IMG_DIR = "F:/风水/风水图片及视频"

def find_image(rel_path):
    if os.path.exists(rel_path): return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files: return os.path.join(root, fname)
    return None

def wsl_to_win(p):
    return p.replace('F:/','F:/').replace('E:/','E:/').replace('C:/','C:/').replace('D:/','D:/')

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
            if a: images.append(wsl_to_win(a)); body_lines.append('\n[图：'+img.group(1)+']\n')
            continue
        if re.match(r'^[-*_]{3,}$',line): continue
        line = re.sub(r'\*\*(.+?)\*\*',r'\1',line)
        body_lines.append(line)
    return title, '\n'.join(body_lines), images

def send_cmd(proc, method, params=None):
    """Send JSON-RPC to MCP server and return response"""
    req = {"jsonrpc":"2.0","id":int(time.time()*1000),"method":method}
    if params: req["params"] = params
    msg = json.dumps(req) + "\n"
    proc.stdin.write(msg); proc.stdin.flush()
    time.sleep(0.5)
    ready, _, _ = select.select([proc.stdout], [], [], 30)
    if ready:
        line = proc.stdout.readline()
        return json.loads(line)
    return {"error":"timeout"}

def call_tool(proc, name, args):
    """Call a specific MCP tool"""
    return send_cmd(proc, "tools/call", {"name":name, "arguments":args})

def main():
    if len(sys.argv) < 2:
        print("Usage: python toutiao_mcp.py article.md")
        sys.exit(1)

    title, body, images = parse_md(sys.argv[1])
    print("="*50)
    print("  "+title)
    print("  "+str(len(images))+" images")
    print("="*50)

    # Start MCP server
    print("\n[0] Starting Playwright MCP...")
    proc = subprocess.Popen(
        ["npx","@playwright/mcp@latest","--executable-path",CHROMIUM],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, env=os.environ
    )
    time.sleep(3)

    # Init
    send_cmd(proc, "initialize", {"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"toutiao-pub","version":"1.0"}})
    send_cmd(proc, "notifications/initialized", {})

    # ============ STEP 1: Login ============
    print("\n[1] Opening login page...")
    r = call_tool(proc, "browser_navigate", {"url":"https://mp.toutiao.com/auth/page/login?redirect_url=%2Fprofile_v4%2Fgraphic%2Fpublish"})
    err = r.get("result",{}).get("isError",False)
    print("   "+("ERR" if err else "OK"))

    print("[2] Login required - scan QR code in browser window!")
    print("   Waiting for you to complete login... (check browser window)")
    print("   使用今日头条App扫码登录")

    # Wait for login - poll URL until publish page
    for i in range(120):
        time.sleep(3)
        r = call_tool(proc, "browser_snapshot", {})
        text = r.get("result",{}).get("content",[{}])[0].get("text","")
        if "graphic/publish" in text or "发布" in text:
            print("   Logged in! Moving to editor...")
            break
        if i % 10 == 0:
            print(f"   Still waiting... ({120-i*3}s remaining)")

    # Navigate directly to publish page
    call_tool(proc, "browser_navigate", {"url":"https://mp.toutiao.com/profile_v4/graphic/publish"})
    time.sleep(5)

    # ============ STEP 3: Snapshot editor ============
    print("[3] Reading editor structure...")
    r = call_tool(proc, "browser_snapshot", {})
    snap = r.get("result",{}).get("content",[{}])[0].get("text","")
    print(f"   Snapshot: {len(snap)} chars")

    # Parse snapshot to find title input and editor
    # Look for textbox/input with "标题"
    title_ref = None
    editor_ref = None

    for line in snap.split('\n'):
        if '标题' in line and 'textbox' in line:
            import re
            m = re.search(r'\[ref=(\w+)\]', line)
            if m: title_ref = m.group(1)
        if 'contenteditable' in line.lower() or 'editor' in line.lower():
            m = re.search(r'\[ref=(\w+)\]', line)
            if m and not editor_ref: editor_ref = m.group(1)

    print(f"   Title ref: {title_ref}")
    print(f"   Editor ref: {editor_ref}")

    # ============ STEP 4: Fill title ============
    if title_ref:
        print("[4] Filling title...")
        call_tool(proc, "browser_type", {"element":title_ref, "text":title})
        print("   OK")
    else:
        print("[4] Title ref not found, trying keyboard...")
        call_tool(proc, "browser_press_key", {"key":"Tab"})
        time.sleep(0.5)
        # Use evaluate to set title
        call_tool(proc, "browser_evaluate", {"expression":f"document.querySelector('input[placeholder*=\"标题\"]').value='{title}'"})
        print("   OK (fallback)")

    # ============ STEP 5: Fill body ============
    print("[5] Filling body...")
    if editor_ref:
        call_tool(proc, "browser_click", {"element":editor_ref})
        time.sleep(0.5)
        call_tool(proc, "browser_type", {"element":editor_ref, "text":body})
    else:
        # Clipboard approach
        call_tool(proc, "browser_evaluate", {"expression":f"navigator.clipboard.writeText({json.dumps(body)})"})
        time.sleep(0.5)
        call_tool(proc, "browser_press_key", {"key":"Control+v"})
    print(f"   OK ({len(body)} chars)")

    # ============ STEP 6: Upload images ============
    print(f"[6] Uploading {len(images)} images...")
    for i, img in enumerate(images):
        call_tool(proc, "browser_file_upload", {"paths":[img]})
        print(f"   [{i+1}/{len(images)}] {Path(img).name}")
        time.sleep(3)

    print("\n=== DONE ===")
    print("Check browser and click Publish!")
    time.sleep(120)
    proc.terminate()

if __name__ == "__main__":
    main()
