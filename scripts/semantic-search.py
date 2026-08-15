#!/usr/bin/env python3
"""
语义搜索工具 — 用火山引擎Doubao代替Exa
基于语义理解搜索知识库文章，不依赖关键词匹配
"""
import requests, json, os, re

VOLC_KEY = "ark-3034ab4f-6b69-4bb9-8b51-fc2bfffc10ff-f9ee1"
HEADERS = {"Authorization": f"Bearer {VOLC_KEY}", "Content-Type": "application/json"}
KB_DIRS = [
    "E:/课程/知识库/02_行业知识/AI营销技巧",
    "E:/课程/知识库/04_自动抓取",
    "E:/课程/知识库/02_行业知识",
]

def semantic_search(query, max_results=5, kb_dirs=None):
    """语义搜索知识库文章，返回最相关的结果"""
    if kb_dirs is None: kb_dirs = KB_DIRS
    
    # 收集最近文章
    articles = []
    for d in kb_dirs:
        if os.path.exists(d):
            for f in sorted(os.listdir(d))[-15:]:
                fp = os.path.join(d, f)
                if f.endswith(".md") and os.path.isfile(fp):
                    try:
                        text = open(fp, encoding="utf-8", errors="ignore").read()[:500]
                        if len(text) > 100:
                            articles.append((f, text[:500]))
                    except: pass
    
    if not articles: return []
    
    # 用Doubao做语义匹配
    prompt = f"""从以下文章中找出与"{query}"语义最相关的{max_results}篇（不是关键词匹配，是理解含义后匹配）。
只返回格式：序号|标题|匹配理由

文章列表：
{' '.join([f'{i+1}. {t[:40]}' for i,(t,_) in enumerate(articles)])}"""
    
    try:
        r = requests.post("https://ark.cn-beijing.volces.com/api/v3/chat/completions",
            headers=HEADERS, json={
                "model": "doubao-1-5-vision-pro-32k-250115",
                "messages": [{"role":"user","content":prompt}],
                "max_tokens": 300
            }, timeout=30)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"]
    except: pass
    return "搜索失败"

if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "AI营销食品行业案例"
    print(f"🔍 语义搜索: {query}")
    print("="*50)
    result = semantic_search(query)
    print(result)
