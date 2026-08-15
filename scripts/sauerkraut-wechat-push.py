#!/usr/bin/env python3
"""
酸菜统一微信推送 v2 — 修复 .docx 文件无法推送的问题

核心改进：
- .docx 文件 → 自动提取文字+图片，分别推送
- 图片文件 → 正常推送
- 其他文件 → 尝试推送

用法不变：
  python sauerkraut-wechat-push.py "消息内容"
  python sauerkraut-wechat-push.py --file /path/to/file
  python sauerkraut-wechat-push.py --subject "标题" "内容"
"""
import subprocess, sys, os, json, time, re, tempfile, zipfile
from datetime import datetime
from pathlib import Path

WX_TARGET = "weixin"
RETRY_WAIT = 35
MAX_RETRIES = 2

# 清除 cron 去重环境变量，避免 hermes send 误判为 cron 自动推送而 skip
_CRON_ENV_VARS = [
    "HERMES_CRON_AUTO_DELIVER_PLATFORM",
    "HERMES_CRON_AUTO_DELIVER_CHAT_ID",
    "HERMES_CRON_AUTO_DELIVER_THREAD_ID",
    "HERMES_CRON_JOB_ID",
]
for _v in _CRON_ENV_VARS:
    os.environ.pop(_v, None)

# 同时清除可能残留的会话环境变量
_SESSION_CRON_VARS = [
    "HERMES_SESSION_PLATFORM",
]
for _v in _SESSION_CRON_VARS:
    if os.environ.get(_v) == "cron":
        os.environ.pop(_v, None)


def extract_docx_text(filepath):
    """Extract text from a .docx file."""
    try:
        from docx import Document
        doc = Document(filepath)
        paras = []
        for p in doc.paragraphs:
            t = p.text.strip()
            if t:
                paras.append(t)
        for tbl in doc.tables:
            for row in tbl.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    paras.append(" | ".join(cells))
        return "\n\n".join(paras) if paras else None
    except Exception as e:
        print(f"⚠️ docx文字提取失败: {e}")
        return None


def extract_docx_images(filepath):
    """Extract embedded images from a .docx file to temp files."""
    imgs = []
    try:
        with zipfile.ZipFile(filepath, 'r') as z:
            for name in z.namelist():
                if name.startswith('word/media/') and name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                    ext = os.path.splitext(name)[1]
                    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                    tmp.write(z.read(name))
                    tmp.close()
                    imgs.append(tmp.name)
    except Exception as e:
        print(f"⚠️ docx图片提取失败: {e}")
    return imgs


def cleanup_temp(files):
    for f in files:
        try:
            if os.path.exists(f):
                os.unlink(f)
        except:
            pass


def send_text(content, subject=None):
    """推送文字到微信（含限流重试）"""
    cmd = ["hermes", "send", "--to", WX_TARGET]
    if subject:
        cmd += ["--subject", subject]
    if content == "-":
        content = sys.stdin.read().strip()
    if not content:
        print("⚠️ 无内容可发送")
        return False
    for attempt in range(MAX_RETRIES):
        try:
            r = subprocess.run(cmd + [content], capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                return True
            err = r.stderr.lower()
            if 'rate limited' in err or 'cooldown' in err:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_WAIT)
                    continue
            print(f"❌ 推送失败: {r.stderr}")
            return False
        except Exception as e:
            print(f"❌ 推送异常: {e}")
            return False
    return False


def send_image(img_path, subject=None):
    """推送图片到微信"""
    cmd = ["hermes", "send", "--to", WX_TARGET]
    if subject:
        cmd += ["--subject", subject]
    for attempt in range(MAX_RETRIES):
        try:
            r = subprocess.run(cmd + [f"MEDIA:{img_path}"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                # 检查 JSON 输出确认不是 cron skip
                try:
                    j = json.loads(r.stdout)
                    if j.get("skipped"):
                        continue
                except:
                    pass
                return True
            err = r.stderr.lower()
            if 'rate limited' in err or 'cooldown' in err:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_WAIT)
                    continue
            print(f"⚠️ 图片推送失败: {r.stderr}")
            return False
        except Exception as e:
            print(f"❌ 图片推送异常: {e}")
            return False
    return False


def _check_not_skipped(r):
    """检查 hermes send 输出是否被 cron 去重跳过，跳过则返回 False"""
    try:
        j = json.loads(r.stdout)
        if j.get("skipped"):
            return False
        return j.get("success", False)
    except:
        return r.returncode == 0


def _send_media(filepath, subject=None):
    """直接以 MEDIA 附件形式推送文件"""
    cmd = ["hermes", "send", "--to", WX_TARGET]
    if subject:
        cmd += ["--subject", subject]
    for attempt in range(MAX_RETRIES):
        try:
            r = subprocess.run(cmd + [f"MEDIA:{filepath}"], capture_output=True, text=True, timeout=60)
            if _check_not_skipped(r):
                return True
            err = r.stderr.lower()
            if 'rate limited' in err or 'cooldown' in err:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_WAIT)
                    continue
            return False
        except Exception as e:
            print(f"❌ 推送异常: {e}")
            return False
    return False


def _fallback_docx(filepath, subject):
    """docx 直推失败时的降级方案：拆文字+图片分别发"""
    import shutil
    temp_files = []
    text = extract_docx_text(filepath)
    if text:
        short = text[:2000] if len(text) > 2000 else text
        if send_text(short, subject=subject):
            print(f"✅ 文字部分推送成功")
        else:
            print(f"⚠️ 文字部分推送失败")
    imgs = extract_docx_images(filepath)
    temp_files.extend(imgs)
    if imgs:
        for i, img in enumerate(imgs):
            if send_image(img):
                print(f"✅ 插图 {i+1}/{len(imgs)} 推送成功")
            else:
                print(f"⚠️ 插图 {i+1}/{len(imgs)} 推送失败")
            time.sleep(1)
    else:
        print(f"ℹ️ 文档中无嵌入图片")
    cleanup_temp(temp_files)
    return True


def _sync_to_desktop(filepath):
    """同步文件到 Windows 桌面"""
    desktop = "C:/Users/P15/Desktop"
    if not os.path.isdir(desktop):
        return
    try:
        import shutil
        dst = os.path.join(desktop, os.path.basename(filepath))
        shutil.copy2(filepath, dst)
        print(f"💻 已同步到桌面: {dst}")
    except:
        pass


def push_file(filepath, subject=None):
    """统一推送入口 — 自动识别文件类型"""
    if not os.path.exists(filepath):
        print(f"❌ 文件不存在: {filepath}")
        return False

    ext = os.path.splitext(filepath)[1].lower()

    # 图片 → 直接发
    if ext in ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'):
        ok = send_image(filepath, subject)
        print(f"{'✅' if ok else '❌'} 图片推送{'成功' if ok else '失败'}: {os.path.basename(filepath)}")
        return ok

    # .docx → 先直接推文件，失败时降级为文字+图片
    if ext == '.docx':
        # 先尝试直推
        ok = _send_media(filepath, subject)
        if ok:
            print(f"✅ .docx直推成功: {os.path.basename(filepath)}")
        else:
            print(f"⚠️ .docx直推失败，降级为拆分文字+图片...")
            ok = _fallback_docx(filepath, subject)
        # 同步到桌面
        _sync_to_desktop(filepath)
        return ok

    # 其他类型 → 尝试MEDIA推送
    print(f"⚠️ {ext} 格式，尝试MEDIA推送...")
    cmd = ["hermes", "send", "--to", WX_TARGET]
    if subject:
        cmd += ["--subject", subject]
    for attempt in range(MAX_RETRIES):
        try:
            r = subprocess.run(cmd + [f"MEDIA:{filepath}"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                print(f"✅ 推送成功: {os.path.basename(filepath)}")
                return True
            err = r.stderr.lower()
            if 'rate limited' in err or 'cooldown' in err:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_WAIT)
                    continue
            print(f"❌ 推送失败: {r.stderr}")
            return False
        except Exception as e:
            print(f"❌ 推送异常: {e}")
            return False
    return False


def send_daily_summary(daily_dir=None):
    today = datetime.now().strftime("%Y-%m-%d")
    if not daily_dir:
        daily_dir = f"E:/课程/每日内容/{today}"
    if not os.path.isdir(daily_dir):
        send_text(f"📭 {today} 暂无生成内容")
        return
    files = [f for f in os.listdir(daily_dir) if f.endswith(('.md', '.docx'))]
    if not files:
        send_text(f"📭 {today} 暂无内容文件")
        return
    platforms = {"抖音": 0, "快手": 0, "小红书": 0, "公众号": 0,
                 "视频号": 0, "知乎": 0, "头条": 0, "其他": 0}
    for f in files:
        for plat in platforms:
            if plat in f:
                platforms[plat] += 1
                break
        else:
            platforms["其他"] += 1
    parts = [f"📅 酸菜内容日报 · {today}", ""]
    for plat, count in platforms.items():
        if count > 0:
            parts.append(f"  {plat}: {count}篇")
    send_text("\n".join(parts), subject="📊 酸菜内容日报")


if __name__ == "__main__":
    subject = None
    content = None
    file_path = None
    mode = "text"

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--subject" and i + 1 < len(args):
            subject = args[i + 1]
            i += 2
        elif args[i] == "--file" and i + 1 < len(args):
            file_path = args[i + 1]
            mode = "file"
            i += 2
        elif args[i] == "--summary":
            mode = "summary"
            i += 1
        elif args[i] == "--daily-dir" and i + 1 < len(args):
            daily_dir = args[i + 1]
            mode = "summary"
            i += 2
        else:
            content = args[i]
            i += 1

    if mode == "summary":
        send_daily_summary(locals().get("daily_dir"))
    elif mode == "file" and file_path:
        push_file(file_path, subject)
    elif content:
        send_text(content, subject)
    else:
        stdin_content = sys.stdin.read().strip()
        if stdin_content:
            send_text(stdin_content, subject)
        else:
            print("❌ 请提供要推送的内容")
            print("用法: python sauerkraut-wechat-push.py '消息'")
            print("       python sauerkraut-wechat-push.py --file /path/to/file")
            print("       echo '内容' | python sauerkraut-wechat-push.py")
            sys.exit(1)
