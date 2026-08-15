#!/usr/bin/env python3
"""Agent-Reach 统一搜索入口 — 整合Agent-Reach(YouTube/RSS/Exa) + Lite(小红书/知乎/微博)"""
import sys, os, json, subprocess, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from search_bridge import search_site, search_bing

# ========== Agent-Reach 接口（已安装的完整版） ==========
def agent_reach_search(keyword, count=5):
    """用Exa MCP做全网语义搜索"""
    try:
        r = subprocess.run(
            ["mcporter", "call", "exa.web_search_exa", f"query={keyword}", f"numResults={count}"],
            capture_output=True, text=True, timeout=15
        )
        lines = r.stdout.strip().split('\n')
        results = []
        current = {}
        for line in lines:
            if line.startswith('Title: '):
                if current:
                    results.append(current)
                current = {'title': line[7:], 'source': 'exa'}
            elif line.startswith('URL: ') and current:
                current['url'] = line[5:]
            elif line.startswith('Highlights:') and current:
                pass  # skip header
            elif current and 'content' not in current:
                current['content'] = line[:200]
        if current:
            results.append(current)
        return results[:count]
    except Exception as e:
        return [{'title': f'Exa搜索不可用: {e}', 'source': 'error'}]

def bilibili_search(keyword, count=5):
    """B站搜索 — 用Agent-Reach的B站API"""
    try:
        r = subprocess.run(
            ["curl", "-s", f"https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={keyword}&page=1"],
            capture_output=True, text=True, timeout=10,
            env={**os.environ, 'BILIBILI_SESSDATA': os.environ.get('BILIBILI_SESSDATA', '')}
        )
        data = json.loads(r.stdout)
        results = []
        for v in data.get('data', {}).get('result', [])[:count]:
            results.append({
                'title': v.get('title', '').replace('<em class="keyword">', '').replace('</em>', ''),
                'url': f'https://www.bilibili.com/video/{v.get("bvid", "")}',
                'play': v.get('play', 0),
                'source': 'bilibili'
            })
        return results
    except:
        # 降级到Bing站内搜索
        items = search_site('bilibili.com', keyword)
        return [{'title': t[:80], 'source': 'bilibili_bing'} for t in items[:count]]

# ========== Lite 接口（旧方案，小红书/知乎/微博用Bing站内搜索） ==========
def lite_search(site, keyword, count=8):
    """站内搜索（Bing索引，无需Cookie）"""
    items = search_site(f'{site}.com', keyword)
    return [{'title': t[:120], 'source': site} for t in items[:count]]

# ========== 统一搜索 ==========
def unified_search(keyword, count=5):
    """全平台搜索 — 专长优先+降级"""
    results = {'keyword': keyword}
    
    # Agent-Reach专长（完整能力）
    print(f'🔍 Exa全网搜索...', file=sys.stderr)
    results['全网搜索'] = agent_reach_search(keyword, count)
    time.sleep(0.5)
    
    # 小红书 — 用Lite方案（Bing索引，不需要Cookie）
    print(f'🔍 小红书...', file=sys.stderr)
    results['小红书'] = lite_search('xiaohongshu', keyword, count)
    time.sleep(0.3)
    
    # 知乎
    print(f'🔍 知乎...', file=sys.stderr)
    results['知乎'] = lite_search('zhihu', keyword, count)
    time.sleep(0.3)
    
    # B站
    print(f'🔍 B站...', file=sys.stderr)
    results['B站'] = bilibili_search(keyword, count)
    time.sleep(0.3)
    
    return results

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法: unified_search.py <关键词> [数量]')
        sys.exit(1)
    
    keyword = ' '.join(sys.argv[1:-1]) if len(sys.argv) > 2 else sys.argv[1]
    count = int(sys.argv[-1]) if len(sys.argv) > 2 and sys.argv[-1].isdigit() else 5
    
    results = unified_search(keyword, count)
    print(json.dumps(results, ensure_ascii=False, indent=2))
