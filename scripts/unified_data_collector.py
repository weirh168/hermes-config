#!/usr/bin/env python3
"""
统一数据采集器 v1.0
=====================
替代 last30days(质量差) + Scrapling(未安装) + 碎片化采集脚本

三层采集架构：
  Layer 1: Firecrawl scrape (主力，稳定可靠，免Key)
  Layer 2: OpenCLI public commands (热榜/公开数据，无需登录)
  Layer 3: web_search (兜底)

用法：
  python unified_data_collector.py --topic "风水布局" --slot fengshui
  python unified_data_collector.py --topic "酸菜 食品安全" --slot sauerkraut
  python unified_data_collector.py --topic "八字命理" --slot mingli
  python unified_data_collector.py --hot  # 采集全网热榜
  python unified_data_collector.py --help

输出：~/.hermes/profiles/{profile}/cron/output/data_collector_{YYYYMMDD}_{slot}.md
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# ============================================================
# 配置
# ============================================================
BASE_OUTPUT_DIR = Path.home() / ".hermes" / "profiles"
PROFILES = {
    "fengshui": BASE_OUTPUT_DIR / "fengshui",
    "sauerkraut": BASE_OUTPUT_DIR / "fengshui",  # 共用fengshui scripts
    "mingli": BASE_OUTPUT_DIR / "mingli",
}

# Firecrawl 配置
FIRECRAWL_CLI = os.environ.get("FIRECRAWL_BIN", "C:/Users/P15/.local/bin/firecrawl")

# OpenCLI 配置
OPENCLI_BIN = "opencli"

# ============================================================
# Layer 1: Firecrawl scrape
# ============================================================
def firecrawl_scrape(urls: list[str], max_pages: int = 5) -> list[dict]:
    """用 Firecrawl scrape 抓取指定URL"""
    results = []
    for url in urls[:max_pages]:
        try:
            cmd = [
                FIRECRAWL_CLI, "scrape", url,
                "--format", "markdown",
                "--only-main-content",
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if r.returncode == 0 and r.stdout.strip():
                results.append({
                    "source": "firecrawl",
                    "url": url,
                    "content": r.stdout[:2000],
                    "ok": True,
                })
            else:
                results.append({
                    "source": "firecrawl",
                    "url": url,
                    "error": r.stderr[:200] or "empty output",
                    "ok": False,
                })
        except Exception as e:
            results.append({
                "source": "firecrawl",
                "url": url,
                "error": str(e)[:200],
                "ok": False,
            })
    return results


def firecrawl_search(keyword: str, max_results: int = 5) -> list[dict]:
    """用 Firecrawl search 搜索关键词"""
    results = []
    try:
        cmd = [
            FIRECRAWL_CLI, "search", keyword,
            "--limit", str(max_results),
            "--json",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if r.returncode == 0 and r.stdout.strip():
            try:
                data = json.loads(r.stdout)
                # Firecrawl v1 returns {"data": {"web": [...]} } or {"data": {...}}
                items = []
                if isinstance(data, dict):
                    d = data.get("data", {})
                    if isinstance(d, dict):
                        # Try common keys: web, results, data
                        for key in ("web", "results", "data"):
                            if key in d and isinstance(d[key], list):
                                items = d[key]
                                break
                        # Fallback: first list value
                        if not items:
                            for v in d.values():
                                if isinstance(v, list):
                                    items = v
                                    break
                    elif isinstance(d, list):
                        items = d
                if items:
                    for item in items[:max_results]:
                        results.append({
                            "source": "firecrawl_search",
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "snippet": item.get("description", "")[:500],
                            "ok": True,
                        })
                else:
                    results.append({"source": "firecrawl_search", "raw": str(data)[:500], "ok": True})
            except json.JSONDecodeError:
                results.append({"source": "firecrawl_search", "raw": r.stdout[:500], "ok": True})
    except Exception as e:
        results.append({"source": "firecrawl_search", "error": str(e)[:200], "ok": False})
    return results


# ============================================================
# Layer 2: OpenCLI public data (no Chrome extension needed)
# ============================================================
def opencli_public_data() -> list[dict]:
    """采集 OpenCLI 公开数据（不需要Chrome扩展连接）"""
    results = []
    
    # Hacker News（公开，无需登录）
    try:
        r = subprocess.run(
            [OPENCLI_BIN, "hackernews", "top", "--limit", "5", "--json"],
            capture_output=True, text=True, timeout=20
        )
        if r.returncode == 0 and r.stdout.strip():
            results.append({
                "source": "opencli_hackernews",
                "content": r.stdout[:1500],
                "ok": True,
            })
    except Exception as e:
        results.append({"source": "opencli_hackernews", "error": str(e)[:100], "ok": False})

    # 一亩三分地热门（公开）
    try:
        r = subprocess.run(
            [OPENCLI_BIN, "1point3acres", "hot", "--json"],
            capture_output=True, text=True, timeout=20
        )
        if r.returncode == 0 and r.stdout.strip():
            results.append({
                "source": "opencli_1point3acres",
                "content": r.stdout[:1500],
                "ok": True,
            })
    except Exception as e:
        results.append({"source": "opencli_1point3acres", "error": str(e)[:100], "ok": False})

    return results


# ============================================================
# Layer 3: DuckDuckGo 兜底搜索 (CLI fallback)
# ============================================================
def web_search_keyword(keyword: str, max_results: int = 5) -> list[dict]:
    """通过 DuckDuckGo CLI 搜索关键词 (兜底)"""
    results = []
    try:
        r = subprocess.run(
            ["ddgr", "--json", "-n", str(max_results), "--noprompt", "--unsafe"] + keyword.split(),
            capture_output=True, text=True, timeout=60
        )
        if r.returncode == 0 and r.stdout.strip():
            import json as _json
            try:
                items = _json.loads(r.stdout)
                for item in items:
                    results.append({
                        "source": "ddgr_search",
                        "title": item.get("title", ""),
                        "url": item.get("url", ""),
                        "snippet": item.get("text", "")[:500],
                        "ok": True,
                    })
            except _json.JSONDecodeError:
                results.append({
                    "source": "ddgr_search",
                    "raw": r.stdout[:1000],
                    "ok": True,
                })
    except FileNotFoundError:
        # ddgr 未安装，尝试使用 curl + Google
        pass
    except Exception as e:
        results.append({
            "source": "web_search",
            "keyword": keyword,
            "error": str(e)[:200],
            "ok": False,
        })

    # 如果 ddgr 也不可用，用 curl 兜底
    if not results:
        try:
            safe_kw = keyword.replace(" ", "+")
            r = subprocess.run(
                ["curl", "-s", "-L",
                 f"https://html.duckduckgo.com/html/?q={safe_kw}"],
                capture_output=True, text=True, timeout=30
            )
            if r.returncode == 0 and r.stdout:
                import re as _re
                # 简单解析 DDG HTML 结果
                links = _re.findall(r'<a rel="nofollow" class="result__a" href="(.*?)">', r.stdout)
                snippets = _re.findall(r'class="snippet">(.*?)</a>', r.stdout)
                for url, snippet in zip(links, snippets):
                    clean = _re.sub(r'<[^>]+>', '', snippet)
                    results.append({
                        "source": "ddg_html_search",
                        "url": url,
                        "snippet": clean[:500],
                        "ok": True,
                    })
        except Exception:
            pass

    return results


# ============================================================
# Hot board collector
# ============================================================
def collect_hot_boards() -> dict:
    """采集全网热榜数据"""
    hot_urls = [
        "https://tophub.today",
        "https://www.toutiao.com/hot-event/hot-board/origin",
        "https://s.weibo.com/top/summary",
    ]
    
    firecrawl_results = firecrawl_scrape(hot_urls, max_pages=2)
    opencli_results = opencli_public_data()
    
    return {
        "firecrawl": firecrawl_results,
        "opencli_public": opencli_results,
        "time": datetime.now().isoformat(),
    }


# ============================================================
# Main collector
# ============================================================
def collect(topic: str, profile: str = "fengshui") -> dict:
    """
    完整采集流程：
    1. Firecrawl search 搜关键词
    2. Firecrawl scrape 抓Top结果
    3. OpenCLI 公开数据
    4. web_search 兜底
    """
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 开始采集: {topic}")
    print(f"  Profile: {profile}")
    print()

    all_data = {
        "topic": topic,
        "profile": profile,
        "time": datetime.now().isoformat(),
        "layers": {},
    }

    # Layer 1: Firecrawl search
    print("  [1/4] Firecrawl 搜索...")
    fc_search = firecrawl_search(topic, max_results=5)
    all_data["layers"]["firecrawl_search"] = fc_search
    print(f"    找到 {len([r for r in fc_search if r.get('ok')])} 个结果")

    # Layer 2: Firecrawl scrape (抓搜索结果中的URL)
    print("  [2/4] Firecrawl 抓取...")
    search_urls = [r["url"] for r in fc_search if r.get("url")]
    if search_urls:
        fc_scrape = firecrawl_scrape(search_urls, max_pages=3)
        all_data["layers"]["firecrawl_scrape"] = fc_scrape
        print(f"    成功抓取 {len([r for r in fc_scrape if r.get('ok')])} 个页面")
    else:
        all_data["layers"]["firecrawl_scrape"] = [{"note": "无URL可抓取", "ok": True}]
        print("    无URL，跳过抓取")

    # Layer 3: OpenCLI public
    print("  [3/4] OpenCLI 公开数据...")
    opencli_data = opencli_public_data()
    all_data["layers"]["opencli_public"] = opencli_data
    ok_count = len([r for r in opencli_data if r.get("ok")])
    print(f"    成功 {ok_count}/{len(opencli_data)} 个数据源")

    # Layer 4: web_search fallback
    print("  [4/4] web_search 兜底...")
    ws_data = web_search_keyword(topic)
    all_data["layers"]["web_search"] = ws_data
    print(f"    完成")

    return all_data


def save_result(data: dict, profile: str, slot_name: str = "collector"):
    """保存采集结果"""
    profile_dir = PROFILES.get(profile, BASE_OUTPUT_DIR / profile)
    output_dir = profile_dir / "cron" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y%m%d")
    filename = f"data_collector_{today}_{slot_name}.md"
    filepath = output_dir / filename

    # 生成Markdown报告
    lines = [
        f"# 数据采集报告",
        f"",
        f"**主题**: {data['topic']}",
        f"**Profile**: {data['profile']}",
        f"**时间**: {data['time']}",
        f"",
        f"---",
        f"",
    ]

    for layer_name, layer_data in data.get("layers", {}).items():
        lines.append(f"## {layer_name}")
        lines.append("")
        
        if isinstance(layer_data, list):
            for item in layer_data:
                if item.get("ok"):
                    if "content" in item:
                        lines.append(f"### ✅ {item.get('url', item.get('source', 'result'))}")
                        lines.append(item["content"][:1000])
                        lines.append("")
                    elif "title" in item:
                        lines.append(f"### ✅ {item.get('title', 'N/A')}")
                        lines.append(f"URL: {item.get('url', 'N/A')}")
                        lines.append(f"摘要: {item.get('snippet', 'N/A')}")
                        lines.append("")
                    elif "keyword" in item:
                        lines.append(f"### ✅ 搜索: {item.get('keyword', '')}")
                        lines.append(item.get("content", "")[:1000])
                        lines.append("")
                else:
                    lines.append(f"### ❌ {item.get('source', 'unknown')}: {item.get('error', 'unknown')}")
                    lines.append("")
        elif isinstance(layer_data, dict):
            for k, v in layer_data.items():
                lines.append(f"### {k}")
                if isinstance(v, list):
                    for item in v:
                        if item.get("ok"):
                            content = item.get("content", json.dumps(item, ensure_ascii=False)[:500])
                            lines.append(content)
                            lines.append("")
                        else:
                            lines.append(f"失败: {item.get('error', 'unknown')}")
                            lines.append("")
                else:
                    lines.append(str(v))
                    lines.append("")
        else:
            lines.append(str(layer_data))
            lines.append("")

    lines.append("---")
    lines.append(f"*由 unified_data_collector.py v1.0 自动生成*")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\n✅ 已保存: {filepath}")
    return filepath


# ============================================================
# CLI
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="统一数据采集器 v1.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
用法示例:
  # 采集风水主题
  python unified_data_collector.py --topic "风水布局 阳宅" --slot fengshui

  # 采集酸菜营销主题
  python unified_data_collector.py --topic "酸菜 食品安全 预制菜" --slot sauerkraut

  # 采集全网热榜
  python unified_data_collector.py --hot

  # 仅采集OpenCLI公开数据
  python unified_data_collector.py --opencli-only
        """,
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--topic", "-t", help="采集主题（关键词）")
    group.add_argument("--hot", "-H", action="store_true", help="采集全网热榜")
    group.add_argument("--opencli-only", action="store_true", help="仅采集OpenCLI公开数据")
    group.add_argument("--list-layers", action="store_true", help="列出可用数据源")

    parser.add_argument("--slot", "-s", default="fengshui",
                        help="采集槽位: fengshui / sauerkraut / mingli")
    parser.add_argument("--output-dir", "-o", help="自定义输出目录")
    parser.add_argument("--json", action="store_true", help="输出JSON格式")

    args = parser.parse_args()

    if args.list_layers:
        print("可用数据源:")
        print("  Layer 1: Firecrawl scrape/search (主力)")
        print("  Layer 2: OpenCLI public commands (热榜)")
        print("  Layer 3: web_search (兜底)")
        print()
        print("可用槽位:")
        for name in PROFILES:
            print(f"  {name}")
        return

    if args.opencli_only:
        data = {"layers": {"opencli_public": opencli_public_data()}, "time": datetime.now().isoformat()}
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    if args.hot:
        data = collect_hot_boards()
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            output_dir = PROFILES.get(args.slot, BASE_OUTPUT_DIR / args.slot)
            out_path = output_dir / "cron" / "output"
            out_path.mkdir(parents=True, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            fp = out_path / f"hot_boards_{ts}.md"
            
            lines = [
                f"# 全网热榜采集",
                f"**时间**: {data['time']}",
                f"",
                f"## Firecrawl 热榜",
                f"",
            ]
            for r in data["firecrawl"]:
                if r.get("ok"):
                    lines.append(f"### {r.get('url', 'N/A')}")
                    lines.append(r.get("content", "")[:1000])
                    lines.append("")
                else:
                    lines.append(f"### ❌ {r.get('url', 'N/A')}: {r.get('error', '')}")
                    lines.append("")
            
            lines.append(f"## OpenCLI 公开数据")
            lines.append("")
            for r in data["opencli_public"]:
                if r.get("ok"):
                    lines.append(f"### ✅ {r['source']}")
                    lines.append(r.get("content", "")[:1000])
                    lines.append("")
                else:
                    lines.append(f"### ❌ {r['source']}: {r.get('error', '')}")
                    lines.append("")
            
            lines.append(f"---")
            lines.append(f"*由 unified_data_collector.py 自动生成*")
            
            with open(fp, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            print(f"✅ 已保存: {fp}")
        return

    # 正常采集
    data = collect(args.topic, args.slot)
    
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        filepath = save_result(data, args.slot, args.topic.replace(" ", "_")[:30])
        
        # 同时保存JSON原始数据
        json_path = filepath.with_suffix(".json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"📄 JSON原始数据: {json_path}")


if __name__ == "__main__":
    main()
