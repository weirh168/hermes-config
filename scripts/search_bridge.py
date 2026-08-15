#!/usr/bin/env python3
"""
search_bridge.py — 向后兼容搜索桥接层

替换原有的 playwright_engine.search_bing / search_site 调用。
对外 API 完全一致，内部自动走 search_failover 故障切换。

用法：
  from search_bridge import search_bing, search_site
  results = search_bing("酸菜 食品安全")
  items = search_site("bilibili.com", "酸菜")

所有调用自动经过 search_failover，享受自动故障切换。

⚠️ PROTECTED: 此文件为搜索架构核心层，禁止修改导入路径。
   如需切换搜索后端，修改 search_failover.py 即可。
"""
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from search_failover import search as _failover_search, init_backends

# 初始化故障状态
init_backends()

def search_bing(keyword, count=10, timeout=15000):
    """
    搜索入口 — 自动故障切换。
    替代原来的 playwright_engine.search_bing()
    """
    result = _failover_search(keyword, count=count, backend="bing")
    if result["success"]:
        return result["results"]
    return []

def search_site(site, keyword, count=10):
    """
    站内搜索 — 自动故障切换。
    替代原来的 playwright_engine.search_site()
    """
    result = _failover_search(f"site:{site} {keyword}", count=count, backend="lite")
    if result["success"]:
        return result["results"]
    return []

# 别名，兼容旧代码
search_baidu = search_bing
