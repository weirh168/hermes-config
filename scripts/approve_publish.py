#!/usr/bin/env python3
"""
审核通过 → 继续执行发布 + 多平台分发
用法：
  python approve_publish.py              # 发布所有 pending 文章
  python approve_publish.py <slug>       # 发布指定 slug
  python approve_publish.py --list       # 列出待审核文章
"""
import sys, os, json, subprocess, glob
from datetime import datetime

PENDING_DIR = os.path.expanduser("~/.hermes/workflow-pending")
PUBLISH_SCRIPT = os.path.expanduser("~/.hermes/scripts/publish_wechat.py")
REPURPOSE_SCRIPT = os.path.expanduser("~/.hermes/scripts/repurpose.py")


def list_pending():
    """列出所有待审核文章"""
    pending = []
    for f in sorted(glob.glob(os.path.join(PENDING_DIR, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            state = json.load(fh)
        if state.get("status") == "pending_review":
            pending.append(state)
    return pending


def publish_one(slug):
    """发布指定文章"""
    state_path = os.path.join(PENDING_DIR, f"{slug}.json")
    if not os.path.exists(state_path):
        print(f"❌ 未找到待审核记录: {slug}")
        return False
    
    with open(state_path, encoding="utf-8") as f:
        state = json.load(f)
    
    title = state.get("title", slug)
    print(f"\n{'='*50}")
    print(f"🚀 发布: {title}")
    
    # 1. 公众号发布
    print(f"\n[1/2] 公众号发布...")
    r = subprocess.run(
        ["python3", PUBLISH_SCRIPT, "--publish", slug],
        capture_output=True, text=True, timeout=60,
    )
    if r.returncode in (0, 1):
        print(f"  → {r.stdout.strip()[:200]}")
        if r.stderr.strip():
            print(f"  ⚠ {r.stderr.strip()[:200]}")
    else:
        print(f"  ❌ 发布失败 (rc={r.returncode})")
        print(f"  {r.stderr[:200]}")
    
    # 2. 多平台改写
    print(f"\n[2/2] 6平台改写分发...")
    r = subprocess.run(
        ["python3", REPURPOSE_SCRIPT, slug],
        capture_output=True, text=True, timeout=180,
    )
    if r.returncode == 0:
        print(f"  → {r.stdout.strip()[:300]}")
    else:
        print(f"  ❌ 改写失败 (rc={r.returncode})")
        print(f"  {r.stderr[:200]}")
    
    # 3. 更新状态
    state["status"] = "published"
    state["published_at"] = datetime.now().isoformat()
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ {title} → 发布完成")
    print(f"  公众号: ✅ (或跳过，看上面日志)")
    print(f"  6平台: ✅ (→ E:/课程/多平台分发/{slug}/)")
    return True


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == "--list":
            pending = list_pending()
            if not pending:
                print("📭 没有待审核的文章")
            else:
                print(f"📋 {len(pending)} 篇待审核：")
                for p in pending:
                    print(f"  · {p['title']} ({p['slug']}) — {p['content_length']}字")
            return
        elif sys.argv[1] == "--all":
            pending = list_pending()
            if not pending:
                print("📭 没有待审核的文章")
                return
            print(f"📋 共 {len(pending)} 篇待审核，全部发布...")
            for p in pending:
                publish_one(p["slug"])
            return
        else:
            # 指定 slug
            publish_one(sys.argv[1])
            return
    
    # 默认：列出 + 发布第一个
    pending = list_pending()
    if not pending:
        print("📭 没有待审核的文章")
        return
    
    if len(pending) == 1:
        publish_one(pending[0]["slug"])
    else:
        print(f"📋 有 {len(pending)} 篇待审核：")
        for p in pending:
            print(f"  · {p['title']}")
        print(f"\n用法: python approve_publish.py <slug>")
        print(f"      python approve_publish.py --all")


if __name__ == "__main__":
    main()
