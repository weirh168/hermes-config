#!/usr/bin/env python3
"""
一鱼多吃内容转化引擎 — 多平台改写步骤
读取已生成的文章 → DeepSeek API 改写为6平台版本 → 分别保存
"""
import sys, os, json, re, time

PUBLISH_DIR = "E:/课程/待发布"
OUTPUT_DIR  = "E:/课程/多平台分发"
SKILL_DIR   = os.path.expanduser("~/.hermes/skills/content/qianjin-content-repurposer")
API_URL     = "https://api.deepseek.com/v1/chat/completions"
API_KEY     = os.environ.get("DEEPSEEK_API_KEY", "")
MODEL       = "deepseek-chat"  # v4 flash

# Fallback: read key from .env file or config
if not API_KEY:
    # Try .env file
    env_path = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                if line.startswith("DEEPSEEK_API_KEY="):
                    API_KEY = line.split("=", 1)[1].strip().strip("'\"")
                    break
    if not API_KEY:
        import yaml
        with open(os.path.expanduser("~/.hermes/config.yaml")) as f:
            cfg = yaml.safe_load(f)
        API_KEY = cfg.get("providers", {}).get("deepseek", {}).get("api_key", "")


def load_skill_prompt():
    """Load the combined system prompt from skill files."""
    parts = []
    
    # Main SKILL.md (transformation rules)
    skill_path = os.path.join(SKILL_DIR, "SKILL.md")
    if os.path.exists(skill_path):
        content = open(skill_path, encoding="utf-8").read()
        # Strip YAML frontmatter
        if content.startswith("---"):
            _, front, body = content.split("---", 2)
            parts.append(body.strip())
        else:
            parts.append(content.strip())
    
    # Reference: platform specs
    ref_path = os.path.join(SKILL_DIR, "references", "platform-specs.md")
    if os.path.exists(ref_path):
        parts.append("\n\n## 平台详细规格\n\n" + open(ref_path, encoding="utf-8").read())
    
    # Reference: quality checklist
    qc_path = os.path.join(SKILL_DIR, "references", "quality-checklist.md")
    if os.path.exists(qc_path):
        parts.append("\n\n## 质量检查表\n\n" + open(qc_path, encoding="utf-8").read())
    
    return "\n\n---\n\n".join(parts)


def call_llm(system_prompt, user_message, max_tokens=16000):
    """Call DeepSeek API."""
    import requests
    resp = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        },
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def parse_platform_versions(full_output):
    """Parse the LLM output into individual platform versions."""
    platforms = {
        "公众号": {"dir": "wechat", "ext": ".md"},
        "小红书": {"dir": "xiaohongshu", "ext": ".md"},
        "抖音": {"dir": "douyin", "ext": ".txt"},
        "知乎": {"dir": "zhihu", "ext": ".md"},
        "B站": {"dir": "bilibili", "ext": ".md"},
        "视频号": {"dir": "shipinhao", "ext": ".txt"},
    }
    
    results = {}
    
    # Try to split by platform headers
    for platform_name in platforms:
        # Look for section headers like "## 版本1：公众号" or "## 版本2：小红书" or "### 正文"
        patterns = [
            f"## 版本\\d+：{platform_name}",
            f"## {platform_name}",
            f"### {platform_name}",
            f"【{platform_name}版",
        ]
        
        found = False
        for pattern in patterns:
            matches = list(re.finditer(pattern, full_output))
            if matches:
                found = True
                break
        
        if not found:
            results[platform_name] = None
            continue
        
        # Extract content from this header to next platform header
        start = matches[0].start()
        # Find next platform header
        end = len(full_output)
        for other_name in platforms:
            if other_name == platform_name:
                continue
            for p2 in patterns:
                for m in re.finditer(p2, full_output):
                    if m.start() > start and m.start() < end:
                        end = m.start()
        
        section = full_output[start:end].strip()
        
        # Try to extract just the body (skip title suggestions, focus on 正文)
        body_match = re.search(r'(?:###\s*正文|###\s*脚本正文|###\s*回答正文|###\s*文案正文)\s*\n(.*?)(?=###|\Z)', section, re.DOTALL)
        if body_match:
            body = body_match.group(1).strip()
        else:
            # Fallback: take the whole section but skip title/header section
            body = section
        
        results[platform_name] = body
    
    return results


def build_user_prompt(article_title, article_content):
    """Build the user message with the source article."""
    return f"""请将以下源文改写成6个平台版本（公众号/小红书/抖音/知乎/B站/视频号）。

源文标题：{article_title}

源文内容：
---
{article_content}
---

请按照SKILL.md中定义的输出格式规范，输出完整的一鱼多吃内容转化报告，包含：
1. 源文分析
2. 6个平台的完整版本（每个含标题建议、正文、配图方案）
3. 质量自检报告
4. 分发建议
"""


def main():
    import argparse
    parser = argparse.ArgumentParser(description="一鱼多吃内容转化")
    parser.add_argument("slug", nargs="?", help="文章 slug（文件名不含扩展名）")
    parser.add_argument("--title", "-t", help="文章标题（可选）")
    parser.add_argument("--content", "-c", help="直接传入正文内容（可选）")
    args = parser.parse_args()
    
    # ── 1. Read article ──
    slug = args.slug
    title = args.title or slug or "未命名文章"
    content = args.content or ""
    
    if slug and not content:
        # Try reading from 待发布 directory
        for ext in [".txt", ".md", ".docx"]:
            path = os.path.join(PUBLISH_DIR, slug + ext)
            if os.path.exists(path):
                with open(path, encoding="utf-8", errors="replace") as f:
                    content = f.read()
                break
        if not content:
            print(f"❌ 找不到文章: {slug}")
            print(f"   查找路径: {PUBLISH_DIR}/{slug}.[txt|md|docx]")
            sys.exit(1)
        
        # Also read title from .title file
        title_path = os.path.join(PUBLISH_DIR, slug + ".title")
        if os.path.exists(title_path):
            with open(title_path, encoding="utf-8") as f:
                title = f.read().strip()
    
    if not content or len(content) < 50:
        print(f"❌ 文章内容太短 ({len(content)} chars)")
        sys.exit(1)
    
    print(f"📄 {title}")
    print(f"   正文: {len(content)} chars")
    
    # ── 2. Load skill prompt ──
    print("\n[1/4] 加载改写引擎...")
    system_prompt = load_skill_prompt()
    print(f"   System prompt: {len(system_prompt)} chars")
    
    # ── 3. Call LLM ──
    print("[2/4] 调用 DeepSeek API 改写中...")
    user_message = build_user_prompt(title, content)
    
    start = time.time()
    try:
        response = call_llm(system_prompt, user_message)
        elapsed = time.time() - start
        print(f"   响应: {len(response)} chars ({elapsed:.1f}s)")
    except Exception as e:
        print(f"❌ API 调用失败: {e}")
        sys.exit(1)
    
    # ── 4. Parse results ──
    print("[3/4] 解析平台版本...")
    versions = parse_platform_versions(response)
    
    # ── 5. Save ──
    print("[4/4] 保存到多平台分发目录...")
    
    base_dir = os.path.join(OUTPUT_DIR, slug)
    os.makedirs(base_dir, exist_ok=True)
    
    # Save the full report
    report_path = os.path.join(base_dir, "_完整报告.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(response)
    
    # Save individual platform versions
    saved = 0
    platform_names = {
        "公众号": "wechat",
        "小红书": "xiaohongshu", 
        "抖音": "douyin",
        "知乎": "zhihu",
        "B站": "bilibili",
        "视频号": "shipinhao",
    }
    
    for platform_name, dir_name in platform_names.items():
        content = versions.get(platform_name)
        if content and len(content) > 50:
            plat_dir = os.path.join(base_dir, dir_name)
            os.makedirs(plat_dir, exist_ok=True)
            
            # Save content
            fname = f"{slug}_{dir_name}.md"
            fpath = os.path.join(plat_dir, fname)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
            
            # Also detect title from content
            title_match = re.search(r'标题[：:]\s*(.*?)[\n\r]', content[:500])
            plat_title = title_match.group(1).strip() if title_match else f"{title} ({platform_name})"
            
            # Save title separately
            with open(os.path.join(plat_dir, f"{slug}_{dir_name}.title"), "w", encoding="utf-8") as f:
                f.write(plat_title)
            
            print(f"  ✅ {platform_name}: {len(content)} chars → {fpath}")
            saved += 1
        else:
            print(f"  ⚠️  {platform_name}: 未找到或内容为空")
    
    # Also save the raw API response for debugging
    with open(os.path.join(base_dir, "_raw_response.md"), "w", encoding="utf-8") as f:
        f.write(response)
    
    print(f"\n✅ 完成: {saved}/6 平台版本已保存到 {base_dir}")
    
    # Output JSON summary for workflow-runner
    summary = {
        "slug": slug,
        "title": title,
        "platforms_saved": saved,
        "total_platforms": 6,
        "output_dir": base_dir,
        "versions": {p: versions.get(p, "")[:50] for p in platform_names},
    }
    print(f"\n---JSON_OUTPUT---\n{json.dumps(summary, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
