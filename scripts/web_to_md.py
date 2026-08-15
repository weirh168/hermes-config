#!/usr/bin/env python3
"""
网页 → 纯净 Markdown 采集器
用法: python3 web_to_md.py <url> [--output /path/file.md] [--no-links] [--include-images] [--json]

依赖: trafilatura, requests (pip3 install trafilatura requests)
特点: 无需浏览器、自动过滤广告/导航/脚本
"""
import sys, os, json, argparse
import trafilatura
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
}


def fetch(url: str, include_links: bool = True, include_images: bool = False,
          min_output_length: int = 100, timeout: int = 15) -> dict:
    """
    采集网页内容并转为 Markdown。

    Returns:
        {"success": bool, "markdown": str, "title": str, "url": str, "length": int, "error": str}
    """
    html = None

    # 方案 A: 用 requests 直接下载（带标准浏览器 UA，兼容性好）
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
        html = resp.text
    except Exception as e:
        # 方案 B: trafilatura 原生下载（支持更多格式/编码）
        try:
            html = trafilatura.fetch_url(url)
        except Exception:
            pass

    if not html:
        return {"success": False, "error": "下载失败（无法获取页面内容）", "url": url}

    # 提取 Markdown
    try:
        result = trafilatura.extract(
            html,
            output_format="markdown",
            include_links=include_links,
            include_images=include_images,
            include_tables=True,
            include_comments=False,
        )
    except Exception as e:
        return {"success": False, "error": f"提取失败: {e}", "url": url}

    if not result or len(result) < min_output_length:
        return {"success": False, "error": f"提取内容不足 ({len(result or '')} chars)", "url": url}

    # 提取标题
    title = url
    for line in result.split("\n"):
        if line.startswith("# "):
            title = line[2:].strip()
            break

    return {
        "success": True,
        "markdown": result,
        "title": title,
        "url": url,
        "length": len(result),
        "error": None,
    }


def main():
    parser = argparse.ArgumentParser(description="网页 → 纯净 Markdown")
    parser.add_argument("url", help="要采集的 URL")
    parser.add_argument("--output", "-o", help="输出文件路径（默认 stdout）")
    parser.add_argument("--no-links", action="store_true", help="不保留链接")
    parser.add_argument("--include-images", action="store_true", help="包含图片引用")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")

    args = parser.parse_args()

    result = fetch(
        args.url,
        include_links=not args.no_links,
        include_images=args.include_images,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(0 if result["success"] else 1)

    if result["success"]:
        md = result["markdown"]
        if args.output:
            os.makedirs(os.path.dirname(os.path.abspath(args.output)) or ".", exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(md)
            size_kb = len(md.encode("utf-8")) / 1024
            print(f"✅ {size_kb:.0f}KB → {args.output}")
        else:
            print(md)
    else:
        print(f"❌ {result['error']}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
