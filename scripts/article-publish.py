#!/usr/bin/env python3
"""
文章发布流程：WPS打开 + 微信推送
用法: python article-publish.py <文件路径> [标题]
"""
import sys, os, subprocess

def publish(filepath, title=None):
    if not os.path.exists(filepath):
        print(f"❌ 文件不存在: {filepath}")
        return False
    
    fname = os.path.basename(filepath)
    if not title:
        title = fname.replace(".md", "").replace("_", " ")
    
    # 0. MD→DOCX转换
    try:
        subprocess.run(["python3", "C:/Users/P15/AppData/Local/hermes/scripts/convert_md_to_docx.py",
                        os.path.dirname(filepath)], capture_output=True, text=True, timeout=30)
        docx_path = filepath.replace(".md", ".docx")
        if os.path.exists(docx_path):
            print(f"✅ DOCX已生成: {docx_path}")
    except:
        pass
    
    # 1. WPS打开（后台，不阻塞）
    win_path = filepath.replace("E:/", "E:/").replace("/", "\\")
    subprocess.Popen(["cmd.exe", "/c", "start", "", win_path], shell=True)
    print(f"✅ WPS已打开: {win_path}")
    
    # 2. 微信推送（带重试）
    content = open(filepath, "r", encoding="utf-8").read()
    for attempt in range(3):
        try:
            r = subprocess.run(
                ["hermes", "send", "--to", "weixin:o9cq80-DqLhkqiw9dWmRLA6xtBj8@im.wechat",
                 "--subject", f"📄 {title}", content],
                capture_output=True, text=True, timeout=30
            )
            if r.returncode == 0:
                print(f"✅ 微信推送成功: {title}")
                return True
            elif "rate limited" in r.stderr:
                wait = (attempt + 1) * 60
                print(f"⏳ 微信限流，{wait}秒后重试...")
                import time
                time.sleep(wait)
            else:
                print(f"⚠️ 微信推送失败: {r.stderr[:100]}")
                break
        except Exception as e:
            print(f"⚠️ 微信异常: {e}")
            break
    
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python article-publish.py <文件路径> [标题]")
        sys.exit(1)
    
    filepath = sys.argv[1]
    title = sys.argv[2] if len(sys.argv) > 2 else None
    publish(filepath, title)
