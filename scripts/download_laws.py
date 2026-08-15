#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 从维基文库下载中国法律全文 -> E:\课程\知识库\21_法律知识
import re
import os
import html
import requests

BASE = "https://zh.wikisource.org/wiki/"
OUT = r"E:\课程\知识库\21_法律知识"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

JOBS = [
    ("中华人民共和国劳动法", "劳动法"),
    ("中华人民共和国劳动合同法", "劳动法"),
    ("中华人民共和国劳动争议调解仲裁法", "劳动法"),
    ("中华人民共和国商标法", "商标法"),
    ("中华人民共和国民法典", "合同法"),
    ("中华人民共和国公司法", "民法"),
]


def fetch(title):
    url = BASE + title
    r = requests.get(url, headers=HEADERS, timeout=40)
    r.encoding = "utf-8"
    t = r.text
    m = re.search(r'<div class="mw-parser-output">(.*?)<div class="printfooter', t, re.S)
    if not m:
        m = re.search(r'<div class="mw-parser-output">(.*?)</div>\s*<div class="catlinks', t, re.S)
    body = m.group(1) if m else t
    text = re.sub(r"<[^>]+>", "", body)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


for title, folder in JOBS:
    try:
        text = fetch(title)
        if len(text) < 500:
            print("WARN {}: 内容过短({}字), 跳过".format(title, len(text)))
            continue
        d = os.path.join(OUT, folder)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, title + ".md")
        with open(path, "w", encoding="utf-8") as f:
            f.write("# " + title + "\n\n> 来源: 维基文库(zh.wikisource.org) · 下载日期 2026-08-07\n\n---\n\n" + text + "\n")
        print("OK {} -> {}/ ({}字)".format(title, folder, len(text)))
    except Exception as e:
        print("FAIL {}: {}".format(title, e))

print("\n完成")
