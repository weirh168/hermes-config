#!/usr/bin/env python3
"""
每日视频健康检查 + 自动重试
运行方式:
  python video-health-check.py           # 检查+报警（由 watchdog 调用）
  python video-health-check.py --retry    # 检查+自动重试（由 10:30 cron 调用）
"""
import sys, os, json, subprocess
from datetime import datetime, timedelta

VIDEO_DIR = "E:/课程/视频输出"
PIPELINE = "C:/Users/P15/AppData/Local/hermes/scripts/daily-video-cron.py"
LOG_FILE = "/tmp/video_health_log.txt"
TODAY = datetime.now().strftime("%Y-%m-%d")


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def get_today_videos():
    """获取今天已生成的视频"""
    today_dir = f"{VIDEO_DIR}/{TODAY}"
    if not os.path.isdir(today_dir):
        return []
    videos = [f for f in os.listdir(today_dir) if f.endswith(".mp4")]
    return sorted(videos)


def check_health():
    """检查今日视频状态"""
    videos = get_today_videos()
    
    if not videos:
        log(f"⚠️ 今日尚无视频")
        return {"healthy": False, "videos": [], "msg": f"今日尚无视频 — {TODAY}"}
    
    # 检查最新视频是否有效 (>500KB)
    latest = os.path.join(f"{VIDEO_DIR}/{TODAY}", videos[-1])
    size_kb = os.path.getsize(latest) / 1024
    
    if size_kb < 500:
        log(f"⚠️ 最新视频太小: {videos[-1]} ({size_kb:.0f}KB)")
        return {"healthy": False, "videos": videos, "msg": f"视频太小 {videos[-1]} ({size_kb:.0f}KB)"}
    
    log(f"✅ 今日视频正常: {len(videos)}个, 最新 {videos[-1]} ({size_kb:.0f}KB)")
    return {"healthy": True, "videos": videos, "msg": None}


def trigger_retry():
    """触发视频重试"""
    log("🔄 自动重试中...")
    try:
        r = subprocess.run(
            [sys.executable, PIPELINE],
            capture_output=True, text=True, timeout=600
        )
        if r.returncode == 0:
            log(f"✅ 重试成功")
            # 推送重试成功消息
            subprocess.run(
                [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
                 "--subject", "📹 视频重试成功",
                 f"自动重试完成: {TODAY}"],
                timeout=15
            )
            return True
        else:
            log(f"❌ 重试失败: {r.stderr[:200]}")
            # 推送失败报警
            subprocess.run(
                [sys.executable, "C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
                 "--subject", "🚨 视频重试失败",
                 f"今日视频生成失败，需人工介入\n{r.stderr[:200]}"],
                timeout=15
            )
            return False
    except Exception as e:
        log(f"❌ 重试异常: {e}")
        return False


if __name__ == "__main__":
    mode = "check"
    for a in sys.argv[1:]:
        if a in ("--retry", "-r"):
            mode = "retry"
        elif a in ("--alert", "-a"):
            mode = "alert"
    
    status = check_health()
    
    if mode == "retry" and not status["healthy"]:
        log("检测到异常 → 自动重试")
        trigger_retry()
    elif mode == "alert" and not status["healthy"]:
        # 仅报警（给 watchdog 用）
        print(status["msg"])
