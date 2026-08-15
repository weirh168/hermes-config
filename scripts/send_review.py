#!/usr/bin/env python3
"""
审核步骤：把文章发到微信端预览 → 等待审核 → 保存 pending 状态
工作流到这里暂停，等用户回复"发布"后继续。
"""
import sys, os, json
from datetime import datetime

PUBLISH_DIR = "E:/课程/待发布"
PENDING_DIR = os.path.expanduser("~/.hermes/workflow-pending")


def main():
    slug = sys.argv[1] if len(sys.argv) > 1 else None
    if not slug:
        print("❌ 用法: send_review.py <slug>")
        sys.exit(1)
    
    # 读文章正文
    content = ""
    for ext in [".txt", ".md"]:
        path = os.path.join(PUBLISH_DIR, slug + ext)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                content = f.read()
            break
    
    if not content:
        print(f"❌ 找不到文章: {PUBLISH_DIR}/{slug}.[txt|md]")
        sys.exit(1)
    
    # 读标题
    title = slug
    title_path = os.path.join(PUBLISH_DIR, slug + ".title")
    if os.path.exists(title_path):
        with open(title_path, encoding="utf-8") as f:
            title = f.read().strip()
    
    # 读配图信息
    images = []
    imgs_path = os.path.join(PUBLISH_DIR, slug + ".imgs")
    if os.path.exists(imgs_path):
        with open(imgs_path) as f:
            images = [l.strip() for l in f if l.strip()]
    
    # 保存 pending 状态
    os.makedirs(PENDING_DIR, exist_ok=True)
    state = {
        "slug": slug,
        "title": title,
        "content_length": len(content),
        "image_count": len(images),
        "timestamp": datetime.now().isoformat(),
        "status": "pending_review",
    }
    state_path = os.path.join(PENDING_DIR, f"{slug}.json")
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    
    # █ 输出预览文本 → Hermes 自动发到微信 █
    print(f"📝 文章审核：{title}")
    print(f"📐 正文 {len(content)} 字 + 配图 {len(images)} 张")
    print()
    print("预览：")
    print("─" * 40)
    # 取前 600 字作为预览
    preview = content[:600]
    print(preview)
    if len(content) > 600:
        print("…")
    print("─" * 40)
    print()
    print("回复「**发布**」或「**通过**」→ 自动发布到公众号 + 6平台分发")
    print("回复「**修改**」后跟修改意见 → 我将调整后重新提交审核")
    print("回复「**取消**」→ 放弃此篇")
    print()
    print(f"🔄 等待审核中… 状态文件: {state_path}")


if __name__ == "__main__":
    main()
