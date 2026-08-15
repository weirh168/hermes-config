#!/usr/bin/env python3
"""
Scrapling MCP Server - 爬虫即服务
通过 MCP 协议暴露 Scrapling 的核心能力，让 Hermes 零代码调用
"""

import sys
import json
import traceback
import logging
import os

# 关闭 Scrapling 的日志输出，避免污染 stdout
logging.getLogger().setLevel(logging.ERROR)

try:
    from scrapling import Fetcher, StealthyFetcher
    from scrapling.parser import Selector
except ImportError:
    Fetcher = StealthyFetcher = Selector = None

def handle_request(request):
    """处理 MCP 请求"""
    action = request.get("action", "")
    
    if action == "list_tools":
        return {
            "tools": [
                {
                    "name": "scrapling_fetch",
                    "description": "抓取网页内容（基础模式，适合普通网站）",
                    "parameters": {
                        "url": "string (必填) - 目标URL",
                        "timeout": "int (可选) - 超时秒数，默认15"
                    }
                },
                {
                    "name": "scrapling_fetch_stealth",
                    "description": "抓取网页内容（隐身模式，适合有反爬的网站）",
                    "parameters": {
                        "url": "string (必填) - 目标URL",
                        "timeout": "int (可选) - 超时秒数，默认30"
                    }
                },
                {
                    "name": "scrapling_extract",
                    "description": "抓取并提取网页指定元素（CSS选择器）",
                    "parameters": {
                        "url": "string (必填) - 目标URL",
                        "css_selector": "string (必填) - CSS选择器，如 '.title', '#content', 'a[href]'",
                        "timeout": "int (可选) - 超时秒数，默认15",
                        "stealth": "bool (可选) - 是否启用反爬模式，默认false"
                    }
                },
                {
                    "name": "scrapling_find_links",
                    "description": "提取网页所有链接",
                    "parameters": {
                        "url": "string (必填) - 目标URL",
                        "filter": "string (可选) - 关键词过滤，只返回包含该词的链接",
                        "timeout": "int (可选) - 超时秒数，默认15"
                    }
                }
            ]
        }
    
    elif action == "call_tool":
        tool = request.get("tool", "")
        params = request.get("parameters", {})
        url = params.get("url", "")
        timeout = params.get("timeout", 15)
        stealth = params.get("stealth", False)
        
        if not url:
            return {"error": "缺少 url 参数"}
        
        try:
            if tool == "scrapling_fetch":
                f = Fetcher()
                resp = f.get(url, timeout=timeout)
                body_str = resp.body.decode('utf-8', errors='replace')[:50000]
                return {
                    "status": resp.status,
                    "body": body_str,
                    "length": len(resp.body)
                }
            
            elif tool == "scrapling_fetch_stealth":
                sf = StealthyFetcher()
                resp = sf.get(url, timeout=timeout)
                body_str = resp.body.decode('utf-8', errors='replace')[:50000]
                return {
                    "status": resp.status,
                    "body": body_str,
                    "length": len(resp.body)
                }
            
            elif tool == "scrapling_extract":
                css = params.get("css_selector", "")
                if not css:
                    return {"error": "缺少 css_selector 参数"}
                
                if stealth:
                    sf = StealthyFetcher()
                    resp = sf.get(url, timeout=timeout)
                else:
                    f = Fetcher()
                    resp = f.get(url, timeout=timeout)
                
                body_str = resp.body.decode('utf-8', errors='replace')
                sel =                 Selector(content=body_str)
                elements = sel.css(css)
                
                results = []
                for el in elements:
                    text = el.text.strip() if el.text else ""
                    attrs = dict(el.attrib) if el.attrib else {}
                    results.append({"text": text[:500], "attrs": attrs})
                
                return {
                    "count": len(results),
                    "results": results[:50],
                    "status": resp.status
                }
            
            elif tool == "scrapling_find_links":
                f = Fetcher()
                resp = f.get(url, timeout=timeout)
                body_str = resp.body.decode('utf-8', errors='replace')
                sel =                 Selector(content=body_str)
                links = sel.css("a[href]")
                
                filter_keyword = params.get("filter", "").lower()
                results = []
                for link in links:
                    href = link.attrib.get("href", "")
                    text = link.text.strip() if link.text else ""
                    if href and not href.startswith(("javascript:", "#", "mailto:")):
                        if not filter_keyword or filter_keyword in href.lower() or filter_keyword in text.lower():
                            results.append({"href": href, "text": text[:100]})
                
                return {
                    "count": len(results),
                    "links": results[:100],
                    "status": resp.status
                }
            
            else:
                return {"error": f"未知工具: {tool}"}
        
        except Exception as e:
            return {"error": str(e), "traceback": traceback.format_exc()}
    
    return {"error": f"未知操作: {action}"}


def main():
    """MCP Server 入口 - 标准输入输出协议"""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_request(request)
            print(json.dumps(response, ensure_ascii=False))
            sys.stdout.flush()
        except json.JSONDecodeError:
            print(json.dumps({"error": "无效的JSON请求"}))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
