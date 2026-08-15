#!/usr/bin/env python3
"""
独立进程下载管理器：逐篇调用 download_one_article.py，每篇独立 Playwright 进程
崩了只丢一篇，不影响后续
"""
import subprocess, json, sys, os, time, re
from pathlib import Path

OUTPUT_DIR = Path("E:/课程/命理知识库/06_外部收集/兰志勇_公众号文章")
RECORD_FILE = OUTPUT_DIR / "_downloaded_titles.json"
URL_FILE = OUTPUT_DIR / "_article_urls.json"
SCRIPT = "C:/Users/P15/AppData/Local/hermes/scripts/download_one_article.py"

def norm_title(t):
    t = t.replace('：', '：').replace('：', '：')
    t = t.replace('，', '，').replace('，', '，')
    t = t.replace('？', '？').replace('？', '？')
    t = re.sub(r'\s+', '', t)
    return t.strip()

def main():
    import re
    
    # 读取已下载记录
    downloaded = set()
    if RECORD_FILE.exists():
        downloaded = set(json.loads(RECORD_FILE.read_text()))
    
    # 读取URL列表
    urls = json.loads(URL_FILE.read_text())
    
    # 过滤待下载
    todo = [a for a in urls if norm_title(a["title"]) not in downloaded]
    
    print(f"📊 总计 {len(urls)} 篇，已完成 {len(urls)-len(todo)} 篇，待下载 {len(todo)} 篇")
    
    if not todo:
        print("✅ 全部完成！")
        return
    
    ok = 0
    fail = 0
    
    for i, art in enumerate(todo, 1):
        title = art["title"]
        url = art["url"]
        
        print(f"\n[{i}/{len(todo)}] {title[:45]}...", end=" ", flush=True)
        
        # 调独立进程
        start = time.time()
        try:
            result = subprocess.run(
                ["python3", SCRIPT, url, title],
                capture_output=True, text=True, timeout=60
            )
            elapsed = time.time() - start
            
            output = result.stdout.strip()
            err = result.stderr.strip()
            
            if "OK|" in output:
                ok += 1
                # 提取图片数
                img = "?"
                for line in output.split("\n"):
                    if line.startswith("OK|"):
                        parts = line.split("|")
                        if len(parts) >= 3:
                            img = parts[2]
                print(f"✅ {img} ({elapsed:.0f}s)")
            elif "ERR|" in output or result.returncode != 0:
                fail += 1
                err_msg = output[:60] if output else err[:60]
                print(f"❌ {err_msg} ({elapsed:.0f}s)")
            else:
                fail += 1
                print(f"❌ 未知错误 ({elapsed:.0f}s)")
                
        except subprocess.TimeoutExpired:
            fail += 1
            print(f"⏰ 超时(60s)")
        except Exception as e:
            fail += 1
            print(f"💥 {e}")
        
        # 进度报告
        if i % 10 == 0 or i == len(todo):
            done = len(urls) - len(todo) + ok
            print(f"\n   📊 进度：{done}/{len(urls)} 篇（本批成功{ok}，失败{fail}）")
        
        time.sleep(1)
    
    print(f"\n{'='*50}")
    print(f"📋 本批：成功 {ok}，失败 {fail}")
    done_total = len(json.loads(RECORD_FILE.read_text())) if RECORD_FILE.exists() else 0
    print(f"📊 累计：{done_total}/{len(urls)} 篇")

if __name__ == "__main__":
    main()
