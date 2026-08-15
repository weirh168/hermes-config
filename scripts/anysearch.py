#!/usr/bin/env python3
"""
AnySearch — 实时命理知识库搜索
支持关键词 + 日主 + 格局 + 十神多维检索
"""
import os, json, re, subprocess

KB_DIRS = [
    "E:/课程/福运堂知识库/02_八字命理/BlindSchool",
    "E:/课程/福运堂知识库/02_八字命理/BlindSchool/_已清洗",
    "E:/课程/命理知识库",
]

CASE_FILE = os.path.join(os.path.dirname(__file__), "case_master_unified.json")

def search_kb(query, max_results=10):
    """搜索知识库"""
    results = []
    for kb_dir in KB_DIRS:
        if not os.path.exists(kb_dir):
            continue
        for root, dirs, files in os.walk(kb_dir):
            for f in files:
                if not f.endswith('.md') and not f.endswith('.txt'):
                    continue
                fp = os.path.join(root, f)
                try:
                    with open(fp, 'r', encoding='utf-8', errors='ignore') as fh:
                        content = fh.read()
                    if query in content:
                        # Find context
                        idx = content.find(query)
                        start = max(0, idx - 50)
                        end = min(len(content), idx + len(query) + 100)
                        ctx = content[start:end].replace('\n', ' ')
                        results.append({
                            'file': f, 'path': fp,
                            'context': f"...{ctx}..."
                        })
                except:
                    pass
    return results[:max_results]

def search_cases(day_master=None, tag=None, source=None, max_results=5):
    """搜索案例库"""
    if not os.path.exists(CASE_FILE):
        return []
    with open(CASE_FILE, 'r', encoding='utf-8') as f:
        cases = json.load(f)
    
    results = []
    for case in cases:
        if day_master and case.get('day_master', '') != day_master:
            continue
        if tag and tag not in str(case.get('tags', [])):
            continue
        if source and source not in case.get('source', ''):
            continue
        results.append(case)
    return results[:max_results]

def search(query, day_master=None, max_results=10):
    """综合搜索"""
    kb = search_kb(query, max_results)
    cases = search_cases(day_master, max_results=max_results)
    return {'kb': kb, 'cases': cases, 'query': query}

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: anysearch.py <关键词> [日主]")
        sys.exit(1)
    
    query = sys.argv[1]
    dm = sys.argv[2] if len(sys.argv) > 2 else None
    
    results = search(query, dm)
    
    print(f"搜索: {query}")
    print(f"\n=== 知识库 ({len(results['kb'])}条) ===")
    for r in results['kb']:
        print(f"  [{r['file']}] {r['context'][:120]}")
    
    print(f"\n=== 案例 ({len(results['cases'])}条) ===")
    for c in results['cases']:
        print(f"  {c.get('bazi','?')} {c.get('name','?')}: {c.get('tags',[])}")
