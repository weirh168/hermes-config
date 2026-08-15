#!/usr/bin/env python3
"""
search_wrapper.py — 统一搜索入口，供所有 cron 脚本和 skill 调用

用法:
  python3 search_wrapper.py <关键词> [--count N] [--backend NAME] [--format compact|json]
  
示例:
  python3 search_wrapper.py "酸菜 食品安全"
  python3 search_wrapper.py "酸菜 食品安全" --backend bing
  python3 search_wrapper.py "酸菜" --format compact
  python3 search_wrapper.py "酸菜" --backend exa  # 如果Exa挂了自动降级
"""
import sys, os, json, argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from search_failover import search, health_check, init_backends

def format_compact(results, keyword):
    """格式化输出为紧凑文本（适合 Cron 脚本消费）"""
    lines = [f"🔍 搜索: {keyword}"]
    for i, r in enumerate(results, 1):
        if isinstance(r, dict):
            title = r.get("title", "")
            source = r.get("source", "")
            url = r.get("url", r.get("link", ""))
            abstract = r.get("abstract", r.get("content", ""))[:100]
            lines.append(f"  {i}. [{source}] {title}")
            if url:
                lines.append(f"     {url}")
            if abstract:
                lines.append(f"     {abstract}")
        else:
            lines.append(f"  {i}. {str(r)[:200]}")
    return "\n".join(lines)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="统一搜索入口")
    parser.add_argument("keyword", help="搜索关键词")
    parser.add_argument("--count", "-n", type=int, default=5, help="结果数量")
    parser.add_argument("--backend", "-b", help="指定后端（exa/bing/baidu/youtube/lite/auto）")
    parser.add_argument("--format", "-f", choices=["compact", "json"], default="compact",
                       help="输出格式")
    parser.add_argument("--health", action="store_true", help="运行健康检查")
    
    args = parser.parse_args()
    
    if args.health:
        hc = health_check()
        print(json.dumps(hc, ensure_ascii=False, indent=2))
        sys.exit(0)
    
    # 自动初始化状态
    init_backends()
    
    # 执行搜索
    backend = None if args.backend == "auto" or args.backend is None else args.backend
    result = search(args.keyword, count=args.count, backend=backend)
    
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if result["success"]:
            print(format_compact(result["results"], args.keyword))
            print(f"\n✅ 使用后端: {result['backend_used']} | 耗时: {result['elapsed_ms']}ms")
            if result["fallback_chain"]:
                print(f"⚠️  故障切换: {' → '.join(result['fallback_chain'])}")
        else:
            print(f"❌ 搜索失败: 所有后端不可用")
            print(f"   尝试过的后端: {', '.join(result['fallback_chain'])}")
            sys.exit(1)
