#!/usr/bin/env python3
"""
Lightweight search API - SearXNG compatible.
Uses Bing scraping (works in China, no API key, no Docker).
Hermes connects via: web.search_backend: searxng, web.searxng_url: http://127.0.0.1:4000
"""
import json, urllib.parse, time
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests
from bs4 import BeautifulSoup

SEARCH_PORT = 4000
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

def search_bing(q, max_results=10):
    """Scrape Bing search results."""
    encoded = urllib.parse.quote(q)
    url = f"https://www.bing.com/search?q={encoded}&count={max_results}"
    resp = requests.get(url, headers=HEADERS, timeout=10)
    resp.raise_for_status()
    
    soup = BeautifulSoup(resp.text, "lxml")
    results = []
    
    for i, li in enumerate(soup.select("#b_results > li.b_algo")):
        if len(results) >= max_results:
            break
        try:
            title_el = li.select_one("h2 a")
            snippet_el = li.select_one(".b_caption p")
            url_el = li.select_one("h2 a")
            title = title_el.get_text(strip=True) if title_el else ""
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""
            link = url_el.get("href", "") if url_el else ""
            if title and link:
                results.append({
                    "title": title,
                    "url": link,
                    "content": snippet,
                    "engine": "bing",
                })
        except Exception:
            continue
    
    return results

class SearchHandler(BaseHTTPRequestHandler):
    def _handle_search(self, q):
        if not q:
            self.send_error(400, "Missing q parameter")
            return
        try:
            results = search_bing(q)
            response = {
                "query": q,
                "results": results,
                "number_of_results": len(results),
            }
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        q = params.get("q", [""])[0]
        self._handle_search(q)

    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len)
        try:
            data = json.loads(body)
            q = data.get("q", "")
        except (json.JSONDecodeError, UnicodeDecodeError):
            q = ""
        self._handle_search(q)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
    
    def log_message(self, format, *args):
        path = getattr(self, 'path', '')
        if "?q=" in path:
            print(f"[search] query ok")

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", SEARCH_PORT), SearchHandler)
    print(f"🔍 Bing Search API running at http://127.0.0.1:{SEARCH_PORT}/?q=test")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
