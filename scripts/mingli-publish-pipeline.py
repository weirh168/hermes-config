#!/usr/bin/env python3
"""
mingli-publish-pipeline.py — 跨平台发布编排器
一鱼多吃：一次内容生产 → 多格式适配 → 多平台分发

用法:
  python mingli-publish-pipeline.py article        # 发布今日文章到所有配置平台
  python mingli-publish-pipeline.py video          # 发布今日视频
  python mingli-publish-pipeline.py moment         # 发布今日朋友圈
  python mingli-publish-pipeline.py article --dry-run  # 预览不发布
  python mingli-publish-pipeline.py --list         # 查看当前配置
"""

import os, sys, json, yaml, subprocess, logging
from datetime import datetime
from pathlib import Path

BASE = "C:/Users/P15/AppData/Local/hermes/scripts"
PUBLISH_DIR = os.path.join(BASE, "publish")
CONFIG_PATH = os.path.join(PUBLISH_DIR, "publish_config.yaml")
LOG_DIR = "C:/Users/P15/AppData/Local/hermes/logs"
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(f"{LOG_DIR}/publish-pipeline.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("publish")

def load_config():
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)

def get_today_paths(config):
    """获取今日内容文件路径"""
    date_str = datetime.now().strftime("%Y-%m-%d")
    date_path = datetime.now().strftime("%Y%m%d")
    
    paths = {}
    # 文章输出目录
    article_dir = config.get("output", {}).get("article", "").format(date=date_str)
    video_dir = config.get("output", {}).get("video", "").format(date=date_str)
    
    # 扫描今日文章文件
    if os.path.exists(article_dir):
        files = sorted(os.listdir(article_dir))
        md_files = [f for f in files if f.endswith(".md") and not f.startswith(".")]
        if md_files:
            paths["article"] = os.path.join(article_dir, md_files[-1])  # 最新的
        txt_files = [f for f in files if f.endswith(".txt")]
        if txt_files:
            paths["moment"] = os.path.join(article_dir, txt_files[-1])
    
    # 扫描今日视频
    if os.path.exists(video_dir):
        files = sorted(os.listdir(video_dir))
        mp4_files = [f for f in files if f.endswith(".mp4")]
        if mp4_files:
            paths["video"] = os.path.join(video_dir, mp4_files[-1])
    
    return paths

def format_for_platform(content_type, filepath, platform):
    """内容格式转换 — 一鱼多吃"""
    if not filepath or not os.path.exists(filepath):
        return None
    
    if content_type == "article":
        with open(filepath) as f:
            text = f.read()
        
        if platform == "wechat_mp":
            # 公众号：完整版 + 封面图
            return {"title": extract_title(text), "content": text, "cover": "auto"}
        elif platform == "toutiao":
            # 头条：SEO优化版（前300字+核心关键词）
            seo_text = text[:3000] if len(text) > 3000 else text
            return {"title": extract_title(text), "content": seo_text}
        elif platform == "xiaohongshu":
            # 小红书：前100字钩子 + 分点 + 标签
            return format_xiaohongshu(text)
        # weibo removed — 2026-07-23
    
    elif content_type == "video":
        # 视频：返回文件路径 + 描述文案
        desc_path = filepath.replace(".mp4", ".txt")
        description = ""
        if os.path.exists(desc_path):
            with open(desc_path) as f:
                description = f.read()[:500]
        return {"video_path": filepath, "description": description}
    
    return None

def extract_title(text):
    """从 markdown 提取标题"""
    lines = text.strip().split("\n")
    for line in lines:
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return "国学文化分享"

def format_xiaohongshu(text):
    """文章→小红书图文笔记"""
    title = extract_title(text)
    # 取前100字作钩子
    hook = text[:100].replace("#", "").replace("*", "").strip()
    # 提取2-3个关键点
    lines = [l.strip() for l in text.split("\n") if l.strip() and not l.startswith("#")]
    points = [l for l in lines if len(l) > 10 and l[0] in "❶❷❸❹❺🔸▶️-•"][:3]
    
    content = f"{hook}\n\n"
    if points:
        content += "\n".join(points) + "\n\n"
    content += "#国学文化 #八字命理 #传统文化 #国学智慧 #福运堂"
    
    return {"title": title[:20], "content": content}

def run_adapter(platform, payload, dry_run=False):
    """调用平台适配器"""
    if dry_run:
        log.info(f"[DRY-RUN] 将发布到 {platform}: {json.dumps(payload, ensure_ascii=False)[:200]}")
        return True
    
    adapter_map = {
        "wechat_mp": "publish_wechat.py",
        "video_platforms": "mingli-video-publish.py",
        "xiaohongshu": f"{PUBLISH_DIR}/adapter_xiaohongshu.py",
        "toutiao": f"{PUBLISH_DIR}/adapter_toutiao.py",
        # "weibo": removed — 2026-07-23
        "bilibili": f"{PUBLISH_DIR}/adapter_bilibili.py",
        "kuaishou": f"{PUBLISH_DIR}/adapter_kuaishou.py",
        "zhihu": f"{PUBLISH_DIR}/adapter_zhihu.py",
    }
    
    script = adapter_map.get(platform)
    if not script:
        log.warning(f"未找到 {platform} 的适配器脚本")
        return False
    
    script_path = script if os.path.isabs(script) else os.path.join(BASE, script)
    if not os.path.exists(script_path):
        log.warning(f"适配器脚本不存在: {script_path}")
        return False
    
    # 传参：platform + payload(json)
    payload_str = json.dumps(payload, ensure_ascii=False)
    cmd = ["python3", script_path, platform, payload_str]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=BASE)
        if result.returncode == 0:
            log.info(f"✅ {platform} 发布成功")
            return True
        else:
            log.error(f"❌ {platform} 发布失败: {result.stderr[:500]}")
            return False
    except subprocess.TimeoutExpired:
        log.error(f"⏰ {platform} 发布超时")
        return False
    except Exception as e:
        log.error(f"💥 {platform} 异常: {e}")
        return False

def publish(content_type, dry_run=False):
    """主流程：发布指定类型的内容到所有配置平台"""
    config = load_config()
    paths = get_today_paths(config)
    
    filepath = paths.get(content_type)
    if not filepath:
        log.warning(f"今日 {content_type} 内容未找到，跳过发布")
        return False
    
    platforms = config.get("publish_map", {}).get(content_type, [])
    if not platforms:
        log.warning(f"{content_type} 未配置发布平台")
        return False
    
    log.info(f"📤 开始发布 {content_type}: {filepath}")
    log.info(f"   目标平台: {', '.join(platforms)}")
    
    results = {}
    for platform in platforms:
        platform_config = config.get(platform, {})
        if not platform_config.get("enabled", False):
            log.info(f"  跳过 {platform}（未启用）")
            results[platform] = "skipped"
            continue
        
        payload = format_for_platform(content_type, filepath, platform)
        if not payload:
            log.warning(f"  跳过 {platform}（格式转换失败）")
            results[platform] = "format_failed"
            continue
        
        success = run_adapter(platform, payload, dry_run)
        results[platform] = "ok" if success else "failed"
    
    # 汇总
    ok_count = sum(1 for v in results.values() if v == "ok")
    total = len([v for v in results.values() if v != "skipped"])
    log.info(f"📊 发布汇总: {ok_count}/{total} 成功")
    
    return ok_count > 0

def list_config():
    """查看当前配置"""
    config = load_config()
    print("📋 跨平台发布配置\n")
    for content_type, platforms in config.get("publish_map", {}).items():
        print(f"  {content_type}:")
        for p in platforms:
            pc = config.get(p, {})
            status = "✅" if pc.get("enabled") else "⏸️"
            print(f"    {status} {p}  ({pc.get('note', '')})")
    print()
    print(f"  输出目录:")
    for k, v in config.get("output", {}).items():
        print(f"    {k}: {v.format(date=datetime.now().strftime('%Y-%m-%d'))}")

if __name__ == "__main__":
    if "--list" in sys.argv:
        list_config()
        sys.exit(0)
    
    dry_run = "--dry-run" in sys.argv
    
    valid_types = ["article", "video", "moment", "all"]
    content_type = None
    for arg in sys.argv[1:]:
        if arg in valid_types:
            content_type = arg
            break
    
    if not content_type:
        print("用法: python mingli-publish-pipeline.py [article|video|moment|all] [--dry-run] [--list]")
        sys.exit(1)
    
    if content_type == "all":
        for ct in ["article", "video", "moment"]:
            publish(ct, dry_run)
    else:
        success = publish(content_type, dry_run)
        sys.exit(0 if success else 1)
