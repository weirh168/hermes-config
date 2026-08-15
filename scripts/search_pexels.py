#!/usr/bin/env python3
"""
Pexels 素材搜索下载（免费图片/视频）
用法: python3 search_pexels.py "query" --count 6 --output /path/out
"""
import sys, os, json, urllib.request, urllib.parse, time

PEXELS_KEY = "WUWkw9CzQmkeWLk22QFStfAsRF8Zms0mc6DQob4KNbmR7CGaL7QTllmE"
PEXELS_VIDEO_KEY = PEXELS_KEY  # same key

def main():
    args = sys.argv[1:]
    query = "feng shui"
    count = 6
    output_dir = "/tmp/pexels_out"

    for i, a in enumerate(args):
        if a == "--count" and i + 1 < len(args):
            count = int(args[i + 1])
        elif a == "--output" and i + 1 < len(args):
            output_dir = args[i + 1]
        elif not a.startswith("--"):
            query = a

    os.makedirs(output_dir, exist_ok=True)
    results = []

    # Search Pexels photos
    url = f"https://api.pexels.com/v1/search?query={urllib.parse.quote(query)}&per_page={count}"
    req = urllib.request.Request(url, headers={
        "Authorization": PEXELS_KEY,
        "User-Agent": "Mozilla/5.0"
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
    except Exception as e:
        print(json.dumps({"error": f"Pexels search failed: {e}"}))
        sys.exit(1)

    photos = data.get("photos", [])
    for idx, photo in enumerate(photos[:count]):
        img_url = photo.get("src", {}).get("medium", "")
        if not img_url:
            continue
        ext = img_url.split(".")[-1].split("?")[0] or "jpg"
        out_path = os.path.join(output_dir, f"img_{idx+1:02d}.{ext}")
        try:
            img_data = urllib.request.urlopen(urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15).read()
            with open(out_path, "wb") as f:
                f.write(img_data)
            print(f"  [{idx+1}/{count}] ✅ {out_path} ({photo.get('photographer','')})")
            results.append(out_path)
        except Exception as e:
            print(f"  [{idx+1}/{count}] ❌ {e}")

    print(json.dumps({"success": True, "paths": results, "count": len(results)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
