#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 从政府网站批量下载法律全文 -> E:\课程\知识库\21_法律知识\{分类}\
import re
import os
import html
import urllib.parse
import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
OUT = r"E:\课程\知识库\21_法律知识"

# 已知 gov 全文链接(必应 site:gov.cn 检索结果)
LAWS = [
    ("中华人民共和国劳动法", "劳动法", "https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_d9aa750028b14b99a776cb93726a360d.html"),
]


def bing_find_gov(title):
    """必应搜索 site:gov.cn 找全文链接"""
    q = urllib.parse.quote("site:gov.cn " + title)
    try:
        r = requests.get("https://www.bing.com/search?q=" + q, headers=HEADERS, timeout=25)
        blocks = re.findall(r'<li class="b_algo".*?</li>', r.text, re.S)
        for b in blocks:
            m = re.search(r'href="(https?://[^"]*gov\.cn[^"]*)"', b)
            if m:
                url = html.unescape(m.group(1))
                if "flk.npc" in url or "samr.gov" in url or "gov.cn" in url and "art" in url:
                    return url
    except Exception:
        pass
    return None


def extract_gov(url):
    r = requests.get(url, headers=HEADERS, timeout=40)
    r.encoding = r.apparent_encoding or "utf-8"
    t = r.text
    m = re.search(r'(<div[^>]*(?:class|id)="[^"]*(?:content|article|TRS_Editor|wzcon|law)[^"]*"[^>]*>.*?)(?:<div|</body>)', t, re.S)
    body = m.group(1) if m else t
    text = re.sub(r"<[^>]+>", "\n", body)
    text = html.unescape(text)
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def main():
    # 1. 已知劳动法
    for title, folder, url in LAWS:
        text = extract_gov(url)
        if len(text) < 1000:
            print("FAIL", title, "内容过短", len(text))
            continue
        d = os.path.join(OUT, folder)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, title + ".md"), "w", encoding="utf-8") as f:
            f.write("# " + title + "\n\n> 来源: 政府网站(" + url.split("/")[2] + ") · 下载 2026-08-07\n\n---\n\n" + text + "\n")
        print("OK", title, len(text), "字")

    # 2. 必应搜索其他法律
    targets = [
        ("中华人民共和国劳动合同法", "劳动法"),
        ("中华人民共和国劳动争议调解仲裁法", "劳动法"),
        ("中华人民共和国商标法", "商标法"),
        ("中华人民共和国民法典", "合同法"),
    ]
    for title, folder in targets:
        url = bing_find_gov(title)
        if not url:
            print("SKIP", title, "未找到 gov 链接")
            continue
        try:
            text = extract_gov(url)
            if len(text) < 1000:
                print("FAIL", title, "内容过短", len(text), url)
                continue
            d = os.path.join(OUT, folder)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, title + ".md"), "w", encoding="utf-8") as f:
                f.write("# " + title + "\n\n> 来源: 政府网站(" + url.split("/")[2] + ") · 下载 2026-08-07\n\n---\n\n" + text + "\n")
            print("OK", title, len(text), "字 <-", url[:80])
        except Exception as e:
            print("FAIL", title, e)


if __name__ == "__main__":
    main()
