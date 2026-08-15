# -*- coding: utf-8 -*-
"""解析百度搜索结果，提取风水热点素材"""
import re, html, json, os

with open(os.path.expanduser("~/baidu.html"), "r", encoding="utf-8", errors="ignore") as f:
    content = f.read()

results = []
try:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(content, "html.parser")
    for div in soup.select("div.result, div.c-container"):
        a = div.find("a", href=True)
        if not a:
            continue
        title = a.get_text(strip=True)
        url = a["href"]
        ab = div.find("div", class_=re.compile("c-abstract"))
        snippet = ab.get_text(strip=True) if ab else ""
        if title and len(title) > 4:
            results.append({"title": title, "url": url, "snippet": snippet[:300]})
except ImportError:
    pass

if not results:
    blocks = re.split(r'<div[^>]*class="[^"]*result[^"]*"', content)
    for b in blocks[1:]:
        m = re.search(r'<h3[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
        if not m:
            continue
        url = html.unescape(m.group(1))
        title = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        sn = re.search(r'class="[^"]*c-abstract[^"]*"[^>]*>(.*?)</div>', b, re.S)
        snippet = re.sub(r"<[^>]+>", "", sn.group(1)).strip() if sn else ""
        if title and len(title) > 4:
            results.append({"title": title, "url": url, "snippet": snippet[:300]})

out = os.path.expanduser("~/baidu_results.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("解析结果数:", len(results))
for r in results[:15]:
    print("•", r["title"])
    print("  URL:", r["url"][:110])
    if r["snippet"]:
        print("  摘要:", r["snippet"][:150])
