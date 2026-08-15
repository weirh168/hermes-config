#!/usr/bin/env python3
"""
公众号 Cookies 提取助手（360浏览器版）

用法：
  1. 在 360 浏览器打开 mp.weixin.qq.com 并登录
  2. 按 F12 → Application → Cookies → mp.weixin.qq.com
  3. 右键任意 cookie → 全选(Ctrl+A) → 复制(Ctrl+C)
  4. 粘贴到文件 cookies_raw.txt
  5. 运行: python get_wechat_cookies.py cookies_raw.txt
"""
import sys, os, json, re

COOKIE_OUT = os.path.expanduser("~/.hermes/.wechat_cookies.json")


def parse_cookies_table(text):
    """从 Chrome DevTools 复制的 cookies 表格文本中提取"""
    cookies = []
    # 兼容两种格式：Tab 分隔 / 空格对齐
    for line in text.strip().split("\n"):
        line = line.strip()
        if not line or line.startswith("Name") or line.startswith("─"):
            continue
        
        # 尝试用多个空格分割（对齐格式）
        parts = re.split(r'\s{2,}', line)
        if len(parts) >= 2:
            name = parts[0].strip()
            value = parts[1].strip() if len(parts) > 1 else ""
            cookies.append({"name": name, "value": value})
        else:
            # Tab 分隔
            if "\t" in line:
                cols = line.split("\t")
                name = cols[0].strip()
                value = cols[1].strip() if len(cols) > 1 else ""
                cookies.append({"name": name, "value": value})

    return cookies


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        # 同时自动打开一个临时网页，显示复制指引
        print(f"""
📋 更简单的方法——在 360 浏览器用这个：

1. 新标签打开 mp.weixin.qq.com（已登录状态）
2. F12 → Console（控制台）
3. 粘贴以下代码然后回车:

   copy(document.cookie)

4. 已复制到剪贴板，在 WSL 运行:

   echo '粘贴内容' > /tmp/cookies_raw.txt
   python {sys.argv[0]} /tmp/cookies_raw.txt
""")
        return

    path = sys.argv[1]
    if not os.path.exists(path):
        print(f"❌ 文件不存在: {path}")
        sys.exit(1)

    with open(path, encoding="utf-8") as f:
        text = f.read().strip()

    # 尝试解析
    cookies = parse_cookies_table(text)

    # 如果是 document.cookie 格式（分号分隔）
    if not cookies and "=" in text and (";" in text or "\n" not in text):
        pairs = [p.strip() for p in text.split(";") if p.strip() and "=" in p]
        for p in pairs:
            name, _, value = p.partition("=")
            cookies.append({"name": name.strip(), "value": value.strip()})

    if not cookies:
        print(f"❌ 无法从文件中解析出 cookies。")
        print(f"   文件内容: {text[:100]}...")
        sys.exit(1)

    # 保存
    os.makedirs(os.path.dirname(COOKIE_OUT), exist_ok=True)
    with open(COOKIE_OUT, "w") as f:
        json.dump(cookies, f, ensure_ascii=False, indent=2)

    print(f"✅ 成功提取 {len(cookies)} 条 cookies")
    print(f"   保存到: {COOKIE_OUT}")
    print(f"\n   现在可以运行:")
    print(f"   python C:/Users/P15/AppData/Local/hermes/scripts/publish_wechat.py --latest")


if __name__ == "__main__":
    main()
