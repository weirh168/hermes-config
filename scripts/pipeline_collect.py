#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline_collect.py — 组合采集流水线（破解采集难关）
串联全部采集工具：搜索 → 解析 → 归档 → 报告

流程:
  ① article_downloader 搜索关键词 → 得URL列表
  ② read_article 解析每篇正文 → 存md
  ③ 归档到知识库 + 生成采集报告
  ④ (可选) yt-dlp 下载视频素材

用法:
  python pipeline_collect.py "八字排盘教程"            # 文章采集
  python pipeline_collect.py "风水布局" --count 5      # 指定数量
  python pipeline_collect.py "立春开运" --video        # 顺带搜视频
"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS = Path(r"C:/Users/P15/AppData/Local/hermes/scripts")
OUT_ARTICLES = Path(r"E:/输出文章/知识库/采集")
OUT_VIDEOS = Path(r"E:/输出文章/知识库/视频素材")
REPORT_DIR = Path(r"E:/输出文章/知识库/采集报告")


def run(cmd, timeout=120):
    """运行命令并捕获输出"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=timeout)
        return r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return "[超时]"
    except Exception as e:
        return f"[错误] {e}"


def extract_urls(text):
    """从article_downloader输出提取URL"""
    urls = re.findall(r'URL: (https?://\S+)', text)
    return [u.rstrip(')').rstrip('】') for u in urls]


def collect_articles(keyword, count=3):
    """①搜索 ②解析 ③归档"""
    OUT_ARTICLES.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"\n{'='*50}\n📚 阶段1: 搜索「{keyword}」\n{'='*50}")
    out = run([sys.executable, str(SCRIPTS / "article_downloader.py"), keyword, "--count", str(count), "--no-download"])
    print(out[-1500:] if len(out) > 1500 else out)
    urls = extract_urls(out)
    print(f"\n🔗 找到 {len(urls)} 个URL")

    results = {'keyword': keyword, 'ts': datetime.now().isoformat(), 'articles': []}
    for i, url in enumerate(urls, 1):
        print(f"\n📄 阶段2: 解析 [{i}/{len(urls)}] {url[:60]}")
        title = f"{datetime.now():%Y%m%d}_{keyword.replace(' ', '_')}_{i}"
        md_path = OUT_ARTICLES / f"{title}.md"
        r = run([sys.executable, str(SCRIPTS / "read_article.py"), url, str(md_path)])
        ok = "✅" in r
        status = "成功" if ok else "失败"
        print(f"   {status}: {r.strip()[-80:] if len(r.strip()) > 80 else r.strip()}")
        results['articles'].append({'url': url, 'ok': ok, 'path': str(md_path) if ok else None, 'log': r[:200]})

    return results


def collect_videos(keyword, max_videos=2):
    """④(可选) 视频素材下载（yt-dlp 搜索）"""
    OUT_VIDEOS.mkdir(parents=True, exist_ok=True)
    print(f"\n{'='*50}\n🎬 阶段3: 视频采集「{keyword}」\n{'='*50}")
    cmd = ["yt-dlp", f"ytsearch{max_videos}:{keyword}",
           "-f", "best[height<=720]", "-o", str(OUT_VIDEOS / f"{datetime.now():%Y%m%d}_{keyword.replace(' ', '_')}_%(title).50s.%(ext)s"),
           "--no-playlist", "--max-downloads", str(max_videos)]
    out = run(cmd, timeout=300)
    print(out[-1200:] if len(out) > 1200 else out)
    return out


def write_report(results):
    """生成采集报告"""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime('%Y%m%d_%H%M')
    report = REPORT_DIR / f"采集报告_{ts}_{results['keyword'].replace(' ', '_')}.md"
    lines = [f"# 采集报告：{results['keyword']}", f"> {results['ts']}", ""]
    ok_n = sum(1 for a in results['articles'] if a['ok'])
    lines.append(f"**结果：{ok_n}/{len(results['articles'])} 篇解析成功**")
    lines.append("")
    for a in results['articles']:
        mark = "✅" if a['ok'] else "❌"
        lines.append(f"- {mark} [{a['url'][:50]}]({a['url']})")
        if a['ok']:
            lines.append(f"  → {a['path']}")
    lines.append("")
    lines.append("## 保存位置")
    lines.append(f"- 文章: `{OUT_ARTICLES}`")
    lines.append(f"- 报告: `{report}`")
    report.write_text('\n'.join(lines), encoding='utf-8')
    return report


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python pipeline_collect.py <关键词> [--count N] [--video]")
        sys.exit(1)
    keyword = sys.argv[1]
    count = 3
    want_video = False
    if '--count' in sys.argv:
        count = int(sys.argv[sys.argv.index('--count') + 1])
    if '--video' in sys.argv:
        want_video = True

    print(f"🚀 组合采集流水线启动：{keyword} (文章{count}篇{' + 视频' if want_video else ''})")
    results = collect_articles(keyword, count)
    if want_video:
        collect_videos(keyword)
    report = write_report(results)
    print(f"\n📊 报告已生成: {report}")
