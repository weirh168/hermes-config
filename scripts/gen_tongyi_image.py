#!/usr/bin/env python3
"""
通义万相批量生图 — 基于 tongyi-image.py 生多张图
用法: python gen_tongyi_image.py "prompt" --count 3 --output /path/dir
"""
import sys, os, json, subprocess, pathlib

def main():
    args = sys.argv[1:]
    prompt = "酸菜产品图"
    count = 1
    output_dir = "/tmp/tongyi_output"

    for i, a in enumerate(args):
        if a == "--count" and i + 1 < len(args):
            count = int(args[i + 1])
        elif a == "--output" and i + 1 < len(args):
            output_dir = args[i + 1]
        elif not a.startswith("--"):
            prompt = a

    pathlib.Path(output_dir).mkdir(parents=True, exist_ok=True)
    results = []

    for idx in range(count):
        out_path = os.path.join(output_dir, f"img_{idx + 1}.png")
        cmd = [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/tongyi-image.py", prompt, out_path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            try:
                data = json.loads(r.stdout)
                if data.get("success"):
                    results.append(data["path"])
                    print(f"  [{idx + 1}/{count}] ✅ {data['path']} ({data['size']} bytes)")
                    continue
            except json.JSONDecodeError:
                pass
        # 失败时尝试备选 prompt
        fallback_prompts = [
            "传统工艺食品，高清摄影",
            "酸菜坛子，实拍风格",
            "中式食品，产品展示",
        ]
        fb = fallback_prompts[idx % len(fallback_prompts)]
        cmd2 = [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/tongyi-image.py", fb, out_path]
        r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=120)
        if r2.returncode == 0:
            try:
                data = json.loads(r2.stdout)
                if data.get("success"):
                    results.append(data["path"])
                    print(f"  [{idx + 1}/{count}] ✅ (fallback) {data['path']}")
                    continue
            except json.JSONDecodeError:
                pass
        print(f"  [{idx + 1}/{count}] ❌ {r.stdout[:100] if r.stdout else 'no output'}")

    if not results:
        print(json.dumps({"error": f"All {count} images failed"}, ensure_ascii=False))
        sys.exit(1)

    print(json.dumps({"success": True, "paths": results, "count": len(results)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
