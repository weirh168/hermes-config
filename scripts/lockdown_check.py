#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =========================================
# 固化保护 - 每5分钟检查（Python版 v2 基线模式）
# 安全策略：
#   - 现有技能绝不删除/移动（基线快照）
#   - 只隔离"基线外新出现"的技能 → skills-disabled/（可恢复）
#   - guard_agent_created / nudge 固化
#   - 记忆文件 444 锁定
#   - curator 保持 PAUSED
# =========================================
import os
import re
import shutil
import subprocess
from datetime import datetime

BASE = r"C:/Users/P15/AppData/Local/hermes/profiles"
PROFILES = ["fengshui", "mingli", "weixin-bazi", "sauerkraut", "coding", "marketing"]

# ====== 技能基线（2026-08-06 固化，当前全部技能=内置+业务，全部保留）======
# 运行基线: python lockdown_check.py --snapshot 可重新生成
SKILL_BASELINE = {
    "fengshui": ["apikey-image-gen", "apple", "article-full-generate", "autonomous-ai-agents", "content-publishing", "creative", "email", "fengshui", "fengshui-article-production", "fengshui-image-prompt", "github", "grok-image-to-video", "hyperframes", "image-recognition", "last30days-cn", "markdown-viewer", "media", "mlops", "note-taking", "open-wps", "productivity", "remotion", "research", "smart-home", "social-media"],
    "mingli": ["apikey-image-gen", "apple", "autonomous-ai-agents", "bazi-analysis-format", "bazi-analysis-template", "creative", "email", "github", "grok-image-to-video", "hyperframes", "mangpai-duanming", "markdown-viewer", "media", "mingli", "mingli-marketing-system", "mingli-pipeline", "mingli-rules", "mlops", "note-taking", "productivity", "remotion", "research", "smart-home", "social-media", "sushi-faze", "xingming-xue"],
    "weixin-bazi": ["apikey-image-gen", "apple", "autonomous-ai-agents", "creative", "email", "github", "grok-image-to-video", "hyperframes", "markdown-viewer", "media", "mingli", "mlops", "note-taking", "productivity", "qq-bazi", "remotion", "research", "smart-home", "social-media", "software-development"],
    "sauerkraut": ["apikey-image-gen", "apple", "autonomous-ai-agents", "creative", "email", "github", "grok-image-to-video", "hyperframes", "markdown-viewer", "media", "mlops", "note-taking", "productivity", "remotion", "research", "smart-home", "social-media"],
    "coding": ["apikey-image-gen", "apple", "autonomous-ai-agents", "creative", "email", "github", "grok-image-to-video", "hyperframes", "markdown-viewer", "media", "mlops", "note-taking", "productivity", "remotion", "research", "smart-home", "social-media", "software-development"],
    "marketing": ["apikey-image-gen", "apple", "article-full-generate", "autonomous-ai-agents", "content-publishing", "creative", "email", "github", "grok-image-to-video", "hyperframes", "image-recognition", "last30days-cn", "markdown-viewer", "marketing", "media", "mlops", "note-taking", "open-wps", "productivity", "remotion", "research", "sauerkraut-marketing-system", "smart-home", "social-media", "software-development", "video-script-generator"],
}

# ====== 关键配置固化值 ======
NUDGE = 99999999


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def snapshot():
    """生成基线（--snapshot 参数）"""
    for p in PROFILES:
        sd = os.path.join(BASE, p, "skills")
        if os.path.isdir(sd):
            items = sorted(s for s in os.listdir(sd) if not s.startswith("."))
            print(f'    "{p}": {json_dumps(items)},')
        else:
            print(f'    "{p}": [],')


def json_dumps(items):
    return "[" + ", ".join(f'"{x}"' for x in items) + "]"


def ensure_memory_locked(profile):
    mem_dir = os.path.join(BASE, profile, "memories")
    if not os.path.isdir(mem_dir):
        return
    for fn in ["MEMORY.md", "USER.md", "memory.md"]:
        fp = os.path.join(mem_dir, fn)
        if not os.path.exists(fp):
            continue
        try:
            mode = os.stat(fp).st_mode & 0o777
            if mode != 0o444:
                os.chmod(fp, 0o444)
                log(f"  🔧 修复 {profile}/{fn} 权限 → 444")
        except Exception as e:
            log(f"  ⚠️ 锁定失败 {profile}/{fn}: {e}")


def ensure_guard_config(profile):
    cfg = os.path.join(BASE, profile, "config.yaml")
    if not os.path.exists(cfg):
        return
    with open(cfg, encoding="utf-8") as f:
        txt = f.read()
    new_txt = txt
    if re.search(r"guard_agent_created:\s*false", new_txt):
        new_txt = re.sub(r"guard_agent_created:\s*false", "guard_agent_created: true", new_txt)
        log(f"  🔧 修复 {profile}: guard_agent_created → true")
    if re.search(r"creation_nudge_interval:\s*99999999", new_txt) is None and re.search(r"creation_nudge_interval:\s*\d+", new_txt):
        new_txt = re.sub(r"creation_nudge_interval:\s*\d+", f"creation_nudge_interval: {NUDGE}", new_txt)
        log(f"  🔧 修复 {profile}: nudge_interval → {NUDGE}")
    if new_txt != txt:
        with open(cfg, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_txt)


def quarantine_unknown_skills(profile):
    """只隔离基线外的新技能，现有技能一律不动"""
    skill_dir = os.path.join(BASE, profile, "skills")
    disabled_dir = os.path.join(BASE, profile, "skills-disabled")
    if not os.path.isdir(skill_dir):
        return
    os.makedirs(disabled_dir, exist_ok=True)
    baseline = set(SKILL_BASELINE.get(profile, []))
    for s in sorted(os.listdir(skill_dir)):
        if s.startswith("."):
            continue
        if s in baseline:
            continue  # 基线技能：绝不移动
        src = os.path.join(skill_dir, s)
        dst = os.path.join(disabled_dir, s)
        if os.path.isdir(src) and not os.path.exists(dst):
            try:
                shutil.move(src, dst)
                log(f"  📦 隔离新技能 {profile}: {s}")
            except Exception as e:
                log(f"  ⚠️ 移动失败 {profile}/{s}: {e}")


def ensure_curator_paused():
    try:
        r = subprocess.run(["hermes", "curator", "status"], capture_output=True, text=True, timeout=30)
        if "PAUSED" not in (r.stdout + r.stderr):
            subprocess.run(["hermes", "curator", "pause"], capture_output=True, text=True, timeout=30)
            log("  🔧 重新暂停 curator")
        else:
            log("  ✅ curator 已暂停")
    except Exception as e:
        log(f"  ⚠️ curator 检查失败: {e}")


def main():
    import sys
    if "--snapshot" in sys.argv:
        snapshot()
        return
    hour = datetime.now().hour
    if hour >= 23 or hour <= 6:
        return
    log("固化+记忆检查...")
    for p in PROFILES:
        ensure_guard_config(p)
        ensure_memory_locked(p)
        quarantine_unknown_skills(p)
    ensure_curator_paused()
    log("检查完成")


if __name__ == "__main__":
    main()
