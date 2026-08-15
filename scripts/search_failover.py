#!/usr/bin/env python3
"""
search_failover.py — 自动故障切换搜索引擎

架构：
  搜索请求 → FailoverRouter → 按优先级依次尝试各后端
                            → 任一成功即返回，全部失败返回空

后端列表（按优先级，分数自动调整）：
  1. exa        — Exa MCP 全网语义搜索（最佳质量，需配置 API Key）
  2. bing       — Bing 爬虫（Scrapling → Playwright 双层，稳定）
  3. baidu      — 百度（sauerkraut-playwright-search → Bing site: 降级）
  4. jina       — Jina Reader（已知URL时读取网页）
  5. youtube    — YouTube 字幕/搜索（yt-dlp）
  6. lite       — 多平台站内搜索（B站/知乎/微博/小红书）

故障检测：
  - 每次搜索记录成功/失败
  - 连续失败的后端自动降权（移到列表末尾）
  - 连续成功的后端自动升权（移到列表头部）
  - 降级状态持久化到 ~/.agent-reach/failover_state.json

⚠️ PROTECTED: 此文件为搜索架构核心层，禁止删除或重命名。
   如需调整后端，修改 BACKENDS 字典即可。
"""

import sys, os, json, time, subprocess, random, hashlib
from pathlib import Path

# ============ 故障状态管理 ============

STATE_DIR = Path.home() / ".agent-reach"
STATE_FILE = STATE_DIR / "failover_state.json"

def load_state():
    """加载故障状态"""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {"backend_scores": {}, "consecutive_failures": {}, "consecutive_successes": {}}

def save_state(state):
    """持久化故障状态"""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2))

def penalize_backend(backend_name, state):
    """后端连续失败，降权"""
    key = f"fail_{backend_name}"
    state["consecutive_failures"][key] = state["consecutive_failures"].get(key, 0) + 1
    state["consecutive_successes"].pop(key.replace("fail_", "succ_"), None)
    score = state["backend_scores"].get(backend_name, 50)
    state["backend_scores"][backend_name] = max(0, score - 10)
    save_state(state)

def reward_backend(backend_name, state):
    """后端连续成功，升权"""
    key = f"succ_{backend_name}"
    state["consecutive_successes"][key] = state["consecutive_successes"].get(key, 0) + 1
    state["consecutive_failures"].pop(f"fail_{backend_name}", None)
    score = state["backend_scores"].get(backend_name, 50)
    state["backend_scores"][backend_name] = min(100, score + 5)
    save_state(state)

def get_sorted_backends(state):
    """按分数排序后端"""
    scores = state.get("backend_scores", {})
    return sorted(scores.keys(), key=lambda x: scores.get(x, 50), reverse=True)

def init_backends():
    """初始化后端分数"""
    state = load_state()
    defaults = {
        "exa": 80,
        "bing": 70,
        "baidu": 60,
        "jina": 65,
        "yt_dlp": 50,
        "lite": 40,
    }
    for name, score in defaults.items():
        state.setdefault("backend_scores", {}).setdefault(name, score)
    save_state(state)
    return state

# ============ 各后端搜索实现 ============

def search_exa(keyword, count=5):
    """后端1: Exa MCP 全网语义搜索"""
    try:
        r = subprocess.run(
            ["mcporter", "call", "exa.web_search_exa",
             f"query={keyword}", f"numResults={count}"],
            capture_output=True, text=True, timeout=15
        )
        if r.returncode != 0:
            return None
        lines = r.stdout.strip().split('\n')
        results = []
        current = {}
        for line in lines:
            line = line.strip()
            if line.startswith('Title: '):
                if current.get('title'):
                    results.append(current)
                current = {'title': line[7:], 'source': 'exa'}
            elif line.startswith('URL: ') and current:
                current['url'] = line[5:]
            elif line.startswith('Highlights:') and current:
                pass
            elif current and 'content' not in current and line:
                current['content'] = line[:200]
        if current.get('title'):
            results.append(current)
        return results[:count] if results else None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None

def search_bing(keyword, count=10):
    """后端2: Bing 爬虫搜索（Scrapling → Playwright 双层）"""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from playwright_engine import search_bing as pb_search
        results = pb_search(keyword)
        if results and len(results) > 0:
            return results[:count]
        return None
    except ImportError:
        return None

def search_baidu(keyword, count=8):
    """后端3: 百度 — 复用 sauerkraut-playwright-search.py 或 Bing site:baidu.com 降级"""
    try:
        import subprocess, json
        env = dict(os.environ, LD_LIBRARY_PATH='C:/Users/P15/AppData/Local/hermes/profiles/fengshui/home/lib/playwright-deps/usr/lib/x86_64-linux-gnu')
        r = subprocess.run(
            [sys.executable, 'C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-playwright-search.py', 'baidu', keyword, str(count)],
            capture_output=True, text=True, timeout=25, env=env
        )
        if r.returncode == 0:
            try:
                data = json.loads(r.stdout)
                if isinstance(data, list) and len(data) > 0:
                    return data[:count]
            except:
                pass
    except:
        pass
    # 降级: Bing site:baidu.com
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from playwright_engine import search_site
        items = search_site('baidu.com', keyword)
        if items:
            return [{'title': t[:200], 'source': 'baidu_bing', 'site': 'baidu'} for t in items[:count]]
    except:
        pass
    return None

def search_jina(query_or_url, count=1):
    """后端4: Jina Reader 读取单个网页（query_or_url=URL时读网页，否则返回None）"""
    try:
        import requests
        if not (query_or_url.startswith("http://") or query_or_url.startswith("https://")):
            return None
        r = requests.get(f"https://r.jina.ai/{query_or_url}", timeout=15)
        if r.status_code == 200:
            text = r.text
            lines = text.split('\n', 1)
            if len(lines) > 1:
                title_line = lines[0].strip()
                content = lines[1].strip()[:3000]
                return {"title": title_line, "content": content, "source": "jina"}
            return {"content": text[:3000], "source": "jina"}
    except:
        pass
    return None

def search_youtube(keyword, count=5):
    """后端5: yt-dlp YouTube 搜索+字幕"""
    try:
        import subprocess
        r = subprocess.run(
            ["yt-dlp", "--flat-playlist", "--print", "%(title)s|%(url)s|%(view_count)s",
             f"--max-results={count}", f"ytsearch{count}:{keyword}",
             "--no-warnings", "-q"],
            capture_output=True, text=True, timeout=20
        )
        if r.returncode == 0 and r.stdout.strip():
            results = []
            for line in r.stdout.strip().split('\n'):
                parts = line.split('|')
                if len(parts) >= 2:
                    results.append({
                        "title": parts[0],
                        "url": parts[1],
                        "source": "youtube"
                    })
            return results if results else None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None

def search_lite(keyword, sites=None, count=5):
    """后端6: Agent-Reach Lite — Bing站内搜索多平台"""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from playwright_engine import search_site
        
        if sites is None:
            sites = ["bilibili", "zhihu", "weibo", "xiaohongshu"]
        
        all_results = []
        for site in sites:
            try:
                items = search_site(f"{site}.com", keyword)
                if not isinstance(items, list):
                    continue
                for item in items[:count]:
                    if isinstance(item, str):
                        all_results.append({
                            "title": item[:120],
                            "source": site,
                            "site": site
                        })
                    elif isinstance(item, dict) and "title" in item:
                        all_results.append(item)
                if len(all_results) >= count:
                    break
            except:
                continue
        return all_results[:count] if all_results else None
    except ImportError:
        return None

# ============ 统一搜索入口 ============

BACKENDS = {
    "exa":        {"fn": search_exa,       "params": lambda kw, c: (kw, c)},
    "bing":       {"fn": search_bing,      "params": lambda kw, c: (kw, c)},
    "baidu":      {"fn": search_baidu,     "params": lambda kw, c: (kw, c)},
    "jina":       {"fn": search_jina,      "params": lambda kw, c: (kw, c)},
    "youtube":    {"fn": search_youtube,   "params": lambda kw, c: (kw, c)},
    "lite":       {"fn": search_lite,      "params": lambda kw, c: (kw, ["bilibili","zhihu","weibo","xiaohongshu"], c)},
}

def search(keyword, count=5, backend=None):
    """
    统一搜索入口，带自动故障切换。
    
    Args:
        keyword: 搜索关键词
        count: 期望结果数
        backend: 指定后端名称（None=自动选择最优）
    
    Returns:
        dict: {
            "success": bool,
            "backend_used": str,
            "results": list,
            "elapsed_ms": int,
            "fallback_chain": list
        }
    """
    state = load_state()
    start = time.time()
    fallback_chain = []
    
    if backend:
        backends_to_try = [backend]
    else:
        backends_to_try = get_sorted_backends(state)
    
    for bname in backends_to_try:
        if bname not in BACKENDS:
            fallback_chain.append(bname)
            continue
        
        fn = BACKENDS[bname]["fn"]
        args = BACKENDS[bname]["params"](keyword, count)
        
        try:
            result = fn(*args) if isinstance(args, tuple) else fn(args)
            elapsed = time.time() - start
            
            if result:
                reward_backend(bname, state)
                return {
                    "success": True,
                    "backend_used": bname,
                    "results": result,
                    "elapsed_ms": int(elapsed * 1000),
                    "fallback_chain": fallback_chain
                }
            else:
                penalize_backend(bname, state)
                fallback_chain.append(bname)
                continue
        except Exception as e:
            penalize_backend(bname, state)
            fallback_chain.append(f"{bname}(error:{str(e)[:30]})")
            continue
    
    return {
        "success": False,
        "backend_used": "none",
        "results": [],
        "elapsed_ms": int((time.time() - start) * 1000),
        "fallback_chain": fallback_chain
    }

def search_multi(keyword, counts_per_backend=None):
    """多后端并行搜索，收集所有可用结果"""
    if counts_per_backend is None:
        counts_per_backend = {"exa": 5, "bing": 10, "baidu": 8, "youtube": 5, "lite": 5}
    
    results = {"keyword": keyword, "backends": {}}
    state = load_state()
    backends = get_sorted_backends(state)
    
    for bname in backends:
        if bname not in BACKENDS or bname not in counts_per_backend:
            continue
        fn = BACKENDS[bname]["fn"]
        count = counts_per_backend[bname]
        args = BACKENDS[bname]["params"](keyword, count)
        try:
            data = fn(*args) if isinstance(args, tuple) else fn(args)
            results["backends"][bname] = {
                "success": bool(data),
                "count": len(data) if data else 0,
                "data": data or []
            }
        except Exception as e:
            results["backends"][bname] = {
                "success": False,
                "count": 0,
                "data": [],
                "error": str(e)[:100]
            }
    
    return results

def health_check():
    """检查所有后端健康状态"""
    state = init_backends()
    results = {}
    
    for bname, config in BACKENDS.items():
        fn = config["fn"]
        params = config["params"]("test", 1)
        try:
            args = params if isinstance(params, tuple) else (params,)
            start = time.time()
            r = fn(*args)
            elapsed = (time.time() - start) * 1000
            results[bname] = {
                "healthy": bool(r),
                "latency_ms": int(elapsed),
                "score": state["backend_scores"].get(bname, 50),
                "sample_count": len(r) if r else 0
            }
        except Exception as e:
            results[bname] = {
                "healthy": False,
                "error": str(e)[:80],
                "score": state["backend_scores"].get(bname, 50)
            }
    
    return results

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="自动故障切换搜索引擎")
    sub = parser.add_subparsers(dest="cmd")
    
    p_search = sub.add_parser("search", help="搜索关键词")
    p_search.add_argument("keyword", help="搜索关键词")
    p_search.add_argument("-n", "--count", type=int, default=5, help="结果数量")
    p_search.add_argument("-b", "--backend", help="指定后端（exa/bing/baidu/youtube/lite）")
    
    sub.add_parser("health", help="检查所有后端健康状态")
    
    p_multi = sub.add_parser("multi", help="多后端并行搜索")
    p_multi.add_argument("keyword", help="搜索关键词")
    
    args = parser.parse_args()
    
    if args.cmd == "search":
        result = search(args.keyword, count=args.count, backend=args.backend)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    elif args.cmd == "health":
        result = health_check()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    elif args.cmd == "multi":
        result = search_multi(args.keyword)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    else:
        parser.print_help()
