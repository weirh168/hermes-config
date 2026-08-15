#!/usr/bin/env python3
"""
从 Chrome/Edge 直接读取公众号 cookies（无需插件）
用法:
  # 1. 关闭 Chrome/Edge 浏览器
  # 2. 运行:
  python extract_wechat_cookies.py

  # 指定浏览器:
  python extract_wechat_cookies.py --browser chrome
  python extract_wechat_cookies.py --browser edge

原理：读取 Chrome 的 SQLite cookies 数据库，过滤 mp.weixin.qq.com 的 cookie。
"""
import sys, os, json, shutil, tempfile, argparse

# 各浏览器 cookies 数据库路径
BROWSER_PATHS = {
    "chrome": "C:/Users/P15/AppData/Local/Google/Chrome/User Data/Default/Network/Cookies",
    "edge": "C:/Users/P15/AppData/Local/Microsoft/Edge/User Data/Default/Network/Cookies",
    "chrome-old": "C:/Users/P15/AppData/Local/Google/Chrome/User Data/Default/Cookies",  # 旧版
}

COOKIE_OUT = os.path.expanduser("~/.hermes/.wechat_cookies.json")


def extract_cookies(db_path):
    """从 Chrome SQLite cookies 数据库提取"""
    if not os.path.exists(db_path):
        return None, f"文件不存在: {db_path}"

    try:
        import sqlite3
    except ImportError:
        return None, "缺少 sqlite3 模块（Python 自带，不应出现）"

    # 复制到临时文件（避免数据库锁）
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    try:
        shutil.copy2(db_path, tmp.name)
        tmp.close()

        conn = sqlite3.connect(tmp.name)
        cursor = conn.cursor()

        # 新版 Chrome 表结构
        try:
            cursor.execute(
                "SELECT host_key, name, value, path, expires_utc, is_secure, is_httponly "
                "FROM cookies WHERE host_key LIKE '%weixin%' OR host_key LIKE '%qq.com%'"
            )
        except sqlite3.OperationalError:
            # 可能表名不同，尝试旧版
            cursor.execute(
                "SELECT host_key, name, value, path, expires_utc, is_secure, is_httponly "
                "FROM cookies WHERE host LIKE '%weixin%' OR host LIKE '%qq.com%'"
            )

        rows = cursor.fetchall()
        conn.close()

        cookies = []
        for row in rows:
            host, name, value, path, expires, secure, httponly = row
            cookies.append({
                "name": name,
                "value": value,
                "domain": host,
                "path": path,
                "httpOnly": bool(httponly),
                "secure": bool(secure),
            })

        os.unlink(tmp.name)
        return cookies, None

    except Exception as e:
        try:
            os.unlink(tmp.name)
        except:
            pass
        return None, str(e)


def main():
    parser = argparse.ArgumentParser(description="从 Chrome/Edge 提取公众号 cookies")
    parser.add_argument("--browser", choices=["chrome", "edge"], default="chrome",
                        help="浏览器 (默认 chrome)")
    args = parser.parse_args()

    db_path = BROWSER_PATHS.get(args.browser)
    if not db_path:
        print(f"❌ 不支持的浏览器: {args.browser}")
        sys.exit(1)

    print(f"🔍 读取 {args.browser} cookies 数据库...")
    print(f"   路径: {db_path}")

    # 检查 Chrome 是否在运行
    try:
        import subprocess
        r = subprocess.run(
            ["C:/Windows/System32/cmd.exe", "/c", "tasklist /FI \"IMAGENAME eq chrome.exe\" 2>nul | findstr chrome"],
            capture_output=True, text=True, timeout=5
        )
        if "chrome" in r.stdout.lower() and args.browser == "chrome":
            print(f"\n⚠️ Chrome 正在运行！请先关闭 Chrome 浏览器再试。")
            print(f"   按 Win+R → 输入 taskkill /f /im chrome.exe → 回车")
            print(f"   或手动关闭所有 Chrome 窗口")
            sys.exit(1)
    except:
        pass

    cookies, err = extract_cookies(db_path)
    if cookies is None:
        print(f"❌ 读取失败: {err}")
        sys.exit(1)

    if not cookies:
        print(f"❌ 未找到 mp.weixin.qq.com 的 cookies。")
        print(f"   请先在 Chrome 中登录 mp.weixin.qq.com，然后关闭浏览器重试。")
        sys.exit(1)

    # 过滤只保留公众号相关的 cookie
    wechat_cookies = [c for c in cookies if "weixin" in c["domain"] or "mp.weixin" in c["domain"]]

    # 保存
    os.makedirs(os.path.dirname(COOKIE_OUT), exist_ok=True)
    with open(COOKIE_OUT, "w") as f:
        json.dump(wechat_cookies, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 成功提取 {len(wechat_cookies)} 条 cookies")
    print(f"   已保存到: {COOKIE_OUT}")
    print(f"\n   现在可以运行：")
    print(f"   python C:/Users/P15/AppData/Local/hermes/scripts/publish_wechat.py --latest")


if __name__ == "__main__":
    main()
