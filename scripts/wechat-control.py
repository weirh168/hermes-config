#!/usr/bin/env python3
"""
微信远程控制中心 - Hermes系统管理
通过微信关键词触发的系统命令

用法（微信中发送以下任一命令）:
  /status    → 系统全状态
  /cron      → Cron任务列表
  /disk      → 磁盘空间
  /health    → 健康检查
  /video 主题 → 触发视频生产
  /article 主题 → 触发文章生产
  /pause ID  → 暂停Cron
  /resume ID → 恢复Cron
  /run ID    → 立即执行Cron
  /restart   → 重启网关
  /snapshot  → 系统快照
  /rollback  → 回滚配置
  /today     → 今日产出汇总
  /help      → 显示此菜单
"""
import sys, os, json, subprocess
from datetime import datetime

# ====== 命令处理器 ======

def cmd_status():
    """系统全状态"""
    lines = ["📊 系统状态 · " + datetime.now().strftime("%H:%M")]
    
    # 网关
    r = subprocess.run(["hermes", "gateway", "status"], capture_output=True, text=True, timeout=5)
    gw = "✅" if "running" in (r.stdout + r.stderr) else "❌"
    lines.append(f"🌐 网关: {gw}")
    
    # 搜索API
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "http://127.0.0.1:4000/search?q=test"], capture_output=True, text=True, timeout=5)
    lines.append(f"🔍 搜索: {'✅' if r.stdout.strip()=='200' else '❌'}")
    
    # Agnes
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "https://apihub.agnes-ai.cn/v1/models"], capture_output=True, text=True, timeout=5)
    lines.append(f"🤖 Agnes: {'✅' if r.stdout.strip()=='200' else '❌'}")
    
    # 磁盘
    r = subprocess.run(["df", "-h", "C:"], capture_output=True, text=True)
    for line in r.stdout.split("\n"):
        if "C:" in line:
            parts = line.split()
            lines.append(f"💾 C盘: {parts[2]}/{parts[1]} ({parts[4]})")
    
    # 内存
    r = subprocess.run(["free", "-h"], capture_output=True, text=True)
    for line in r.stdout.split("\n"):
        if "Mem:" in line:
            parts = line.split()
            lines.append(f"🧠 内存: {parts[2]}/{parts[1]}")
    
    return "\n".join(lines)

def cmd_cron():
    """Cron列表"""
    r = subprocess.run(["hermes", "cron", "list"], capture_output=True, text=True, timeout=5)
    lines = ["⏰ Cron任务:"]
    for line in r.stdout.split("\n"):
        if "[active]" in line or "[paused]" in line or "Name:" in line:
            lines.append("  " + line.strip())
    return "\n".join(lines[:20])  # 限制长度

def cmd_disk():
    """磁盘空间"""
    lines = ["💾 磁盘空间:"]
    for mount in ["C:", "D:", "E:", "F:"]:
        r = subprocess.run(["df", "-h", mount], capture_output=True, text=True, timeout=5)
        for line in r.stdout.split("\n"):
            if mount in line:
                parts = line.split()
                lines.append(f"  {mount}: {parts[2]}/{parts[1]} ({parts[4]})")
    return "\n".join(lines)

def cmd_health():
    """健康检查"""
    r = subprocess.run(["python3", os.path.expanduser("~/.hermes/scripts/system-protect.py"), "verify"], capture_output=True, text=True, timeout=15)
    return "🩺 健康检查:\n" + r.stdout.strip()

def cmd_video(topic):
    """触发视频生产"""
    subprocess.Popen([
        "python3", os.path.expanduser("~/.hermes/scripts/sauerkraut-video-pipeline.py"),
        topic, "--platform", "douyin"
    ])
    return f"🎬 视频生产已启动: {topic}\n完成后自动推送"

def cmd_article(topic):
    """触发文章生产"""
    subprocess.Popen([
        "hermes", "-p", "fengshui", "chat", "-q", f"写一篇风水文章: {topic}，写完推送到微信"
    ])
    return f"📝 文章生产已启动: {topic}"

def cmd_pause(job_id):
    """暂停Cron"""
    r = subprocess.run(["hermes", "cron", "pause", job_id], capture_output=True, text=True, timeout=5)
    return f"⏸️ 已暂停: {job_id}" if r.returncode == 0 else f"❌ {r.stderr[:100]}"

def cmd_resume(job_id):
    """恢复Cron"""
    r = subprocess.run(["hermes", "cron", "resume", job_id], capture_output=True, text=True, timeout=5)
    return f"▶️ 已恢复: {job_id}" if r.returncode == 0 else f"❌ {r.stderr[:100]}"

def cmd_run(job_id):
    """立即执行Cron"""
    r = subprocess.run(["hermes", "cron", "run", job_id], capture_output=True, text=True, timeout=5)
    return f"🏃 已触发: {job_id}"

def cmd_snapshot():
    """系统快照"""
    r = subprocess.run(["python3", os.path.expanduser("~/.hermes/scripts/system-protect.py"), "snapshot"], capture_output=True, text=True, timeout=5)
    return r.stdout.strip()

def cmd_today():
    """今日产出"""
    today = datetime.now().strftime("%Y-%m-%d")
    lines = [f"📅 今日产出 · {today}"]
    
    # 检查各目录
    dirs = {
        "视频": f"E:/课程/视频/",
        "每日内容": f"E:/课程/每日内容/{today}/",
        "电商竞品": f"E:/课程/知识库/06_电商竞品/",
        "视频素材": f"E:/课程/知识库/07_视频素材灵感/",
    }
    
    for name, path in dirs.items():
        if os.path.exists(path):
            count = len(os.listdir(path))
            if count > 0:
                lines.append(f"  {name}: {count}个文件")
    
    return "\n".join(lines) if len(lines) > 1 else lines[0] + "\n  今日暂无产出"

def cmd_help():
    """帮助菜单"""
    return """📋 微信远程命令:

🔍 查看:  /status /cron /disk /health /today
🎬 生产:  /video 主题  /article 主题
⏯️ 控制:  /pause ID /resume ID /run ID
🛡️ 防护:  /snapshot /rollback
❓ 帮助:  /help

直接发消息即可执行对应命令"""

# ====== 路由 ======
ROUTES = {
    "/status":  (cmd_status, 0),
    "/cron":    (cmd_cron, 0),
    "/disk":    (cmd_disk, 0),
    "/health":  (cmd_health, 0),
    "/today":   (cmd_today, 0),
    "/help":    (cmd_help, 0),
    "/snapshot":(cmd_snapshot, 0),
    "/video":   (cmd_video, 1),
    "/article": (cmd_article, 1),
    "/pause":   (cmd_pause, 1),
    "/resume":  (cmd_resume, 1),
    "/run":     (cmd_run, 1),
}

def handle(msg):
    """处理微信消息，返回响应"""
    msg = msg.strip()
    
    # 匹配命令
    for cmd, (handler, nargs) in ROUTES.items():
        if msg.startswith(cmd):
            if nargs == 0:
                return handler()
            else:
                arg = msg[len(cmd):].strip()
                if arg:
                    return handler(arg)
                else:
                    return f"❌ {cmd} 需要参数。如: {cmd} 主题内容"
    
    return None  # 不是命令，正常对话

if __name__ == "__main__":
    if len(sys.argv) > 1:
        msg = " ".join(sys.argv[1:])
        result = handle(msg)
        if result:
            print(result)
        else:
            print("不是系统命令，正常处理")
    else:
        print(cmd_status())
