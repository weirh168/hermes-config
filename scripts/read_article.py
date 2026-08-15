#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
read_article.py — 免登录文章解析工具 v2
把需要登录才能看的公众号/知乎/微博等链接解析为markdown正文
三通道依次尝试：Jina Reader → 直接抓取 → Firecrawl搜索

用法:
    python read_article.py <URL> [输出md路径]
    python read_article.py "https://mp.weixin.qq.com/s/xxx"
"""
import re
import sys
import urllib.request
import urllib.parse
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

OUT_BASE = Path(r"E:/输出文章/知识库/采集")
OUT_BASE.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


class _TextExtractor(HTMLParser):
    """提取HTML正文文本"""
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0
        self.script_style = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript', 'iframe'):
            self.script_style += 1
        if tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'li', 'section', 'article'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'iframe'):
            self.script_style = max(0, self.script_style - 1)

    def handle_data(self, data):
        if self.script_style == 0:
            t = data.strip()
            if t:
                self.parts.append(t + '\n')

    def text(self):
        raw = ''.join(self.parts)
        raw = re.sub(r'\n{3,}', '\n\n', raw)
        return raw.strip()


def fetch_jina(url, timeout=45):
    """通道1: Jina Reader"""
    jina_url = f"https://r.jina.ai/{urllib.parse.quote(url, safe='')}"
    req = urllib.request.Request(jina_url, headers={
        'User-Agent': UA, 'Accept': 'text/plain,text/markdown,*/*'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode('utf-8', errors='ignore')


def fetch_direct(url, timeout=45):
    """通道2: 直接抓取HTML并提取正文"""
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
    p = _TextExtractor()
    p.feed(html)
    text = p.text()
    return text


def fetch(url):
    """三通道依次尝试"""
    errors = []
    for name, fn in [('Jina', fetch_jina), ('直连', fetch_direct)]:
        try:
            text = fn(url)
            if text and len(text.strip()) >= 80:
                return text, name
            errors.append(f"{name}:内容过短({len(text or '')}字)")
        except Exception as e:
            errors.append(f"{name}:{type(e).__name__}")
    return None, '; '.join(errors)


def guess_title(text, url):
    for line in text.split('\n')[:20]:
        s = line.strip().strip('#').strip()
        if 4 <= len(s) <= 60:
            return s.replace('/', '_').replace('\\', '_').replace(':', '_').replace('?', '')
    return url.rstrip('/').split('/')[-1][:40] or f"article_{datetime.now():%Y%m%d_%H%M}"


def main():
    if len(sys.argv) < 2:
        print("用法: python read_article.py <URL> [输出路径]")
        sys.exit(1)
    url = sys.argv[1]
    print(f"📄 解析中: {url[:60]}...")
    text, channel = fetch(url)
    if not text:
        print(f"❌ 解析失败（{channel}）")
        print("   建议: 用 article_downloader.py '关键词' 搜索白名单站点，或人工处理")
        sys.exit(1)
    if len(sys.argv) >= 3:
        out = Path(sys.argv[2])
    else:
        title = guess_title(text, url)
        out = OUT_BASE / f"{datetime.now():%Y%m%d}_{title}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# 来源: {url}\n# 通道: {channel}\n\n{text}", encoding='utf-8')
    print(f"✅ 解析成功（{channel}）: {len(text)}字")
    print(f"   保存: {out}")


if __name__ == '__main__':
    main()
