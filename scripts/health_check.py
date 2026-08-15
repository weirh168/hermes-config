"""
Hermes系统健康检查脚本 — Windows版
每日巡检：Gateway/系统资源/Profile状态/微信告警
用法: python health_check.py [--no-notify]
"""
import sys, os, subprocess, json, time, platform
from pathlib import Path
from datetime import datetime, timedelta

HERMES_HOME = Path("C:/Users/P15/AppData/Local/hermes")
REPORT_DIR = Path("E:/输出文章/运维报告")
ALERTS_FILE = HERMES_HOME / "cache" / "alerts.jsonl"
GATEWAY_LOG = HERMES_HOME / "logs" / "gateway.log"
WECHAT_CHAT_ID = "o9cq80-DqLhkqiw9dWmRLA6xtBj8@im.wechat"

results = []
issues = []

def check(label, ok, detail=""):
    icon = "✅" if ok else "❌"
    results.append(f"{icon} {label}" + (f"  — {detail}" if detail else ""))
    if not ok:
        issues.append(f"{label}: {detail}" if detail else label)

def get_gateway_status():
    """检查Gateway进程"""
    try:
        import psutil
        for proc in psutil.process_iter(["pid", "name", "cmdline", "memory_info"]):
            try:
                cmdline = " ".join(proc.info["cmdline"] or [])
                if "hermes" in cmdline.lower() and "gateway" in cmdline.lower():
                    mem_mb = round(proc.info["memory_info"].rss / 1024 / 1024, 1)
                    return True, f"PID {proc.info['pid']}, {mem_mb} MB"
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except ImportError:
        pass
    return False, "未找到Gateway进程"

def get_system_metrics():
    """Windows系统资源"""
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        mem_pct = mem.percent
        mem_avail = round(mem.available / 1024 / 1024 / 1024, 1)
        
        disks = {}
        for part in psutil.disk_partitions():
            if part.mountpoint in ["C:\\", "D:\\", "E:\\", "F:\\", "C:", "D:", "E:", "F:"]:
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    disks[part.mountpoint] = f"{usage.percent}%"
                except:
                    pass
        
        return cpu, mem_pct, mem_avail, disks
    except Exception as e:
        return None, None, None, None

def check_gateway_log():
    """分析Gateway日志异常"""
    errors = 0
    warnings = 0
    if GATEWAY_LOG.exists():
        cutoff = datetime.now() - timedelta(hours=24)
        try:
            with open(GATEWAY_LOG, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        ts_str = line[:19]
                        ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
                        if ts < cutoff:
                            continue
                        if " ERROR " in line:
                            errors += 1
                        if " WARNING " in line:
                            warnings += 1
                    except:
                        continue
        except:
            pass
    return errors, warnings

def check_profile_cron_health():
    """检查有cron的Profile状态（只检查预期有独立cron的profile）"""
    # 有独立cron的profile（sauerkraut的cron在fengshui管理）
    cron_profiles = ["fengshui", "weixin-bazi", "mingli"]
    missing = []
    for pname in cron_profiles:
        cron_dir = HERMES_HOME / "profiles" / pname / "cron"
        if not cron_dir.exists():
            missing.append(pname)
            continue
        if not (cron_dir / "jobs.json").exists():
            missing.append(pname)
    return missing

def notify_wechat(message):
    """通过hermes CLI发送微信消息（备用方案）"""
    if "--no-notify" in sys.argv:
        print("  [SKIP] 微信通知（--no-notify模式）")
        return
    
    # 尝试通过hermes CLI发送
    try:
        r = subprocess.run(
            ["C:/Users/P15/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe",
             "-m", "hermes", "-p", "weixin-bazi", "chat", "-c", message],
            capture_output=True, text=True, timeout=30
        )
        if r.returncode == 0:
            print("  ✅ 微信通知已发送")
            return True
    except Exception as e:
        print(f"  ⚠️ 微信通知失败: {e}")
    return False

def main():
    print(f"\n==================================================")
    print(f"  Hermes系统健康检查 — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"==================================================\n")
    
    # 1. Gateway状态
    gw_ok, gw_detail = get_gateway_status()
    check("Gateway进程", gw_ok, gw_detail)
    
    # 2. 系统资源
    cpu, mem_pct, mem_avail, disks = get_system_metrics()
    if cpu is not None:
        check("CPU使用率", cpu < 85, f"{cpu}%")
        check("内存使用率", mem_pct < 95, f"{mem_pct}% ({mem_avail}GB可用)")
        for mount, pct in disks.items():
            pct_num = float(pct.replace("%", ""))
            check(f"磁盘{mount}", pct_num < 90, f"{pct}")
    else:
        check("系统资源检测", False, "psutil不可用")
    
    # 3. Gateway日志
    errors, warnings = check_gateway_log()
    check("Gateway日志(24h)", errors < 50, f"ERROR: {errors}, WARNING: {warnings}")
    
    # 4. Profile cron状态
    cron_missing = check_profile_cron_health()
    check("Profile Cron数据库", len(cron_missing) == 0, f"缺失: {', '.join(cron_missing)}" if cron_missing else "全部正常")
    
    # 5. 关键进程
    critical_procs = {"hermes.exe": "Hermes"}
    found_procs = {}
    try:
        import psutil
        for proc in psutil.process_iter(["name"]):
            try:
                name = proc.info["name"].lower() if proc.info["name"] else ""
                for cp in critical_procs:
                    if cp in name:
                        found_procs[cp] = found_procs.get(cp, 0) + 1
            except:
                pass
    except:
        pass
    
    for cp, label in critical_procs.items():
        count = found_procs.get(cp, 0)
        check(f"{label}进程", count > 0, f"运行中: {count}" if count else "未找到")
    
    # 5b. OmniRoute检查（通过端口）
    try:
        import urllib.request
        try:
            req = urllib.request.Request("http://127.0.0.1:20128/v1/models", method="GET")
            with urllib.request.urlopen(req, timeout=3) as resp:
                check("OmniRoute网关", resp.status == 200, "正常响应")
        except:
            check("OmniRoute网关", False, "未响应（可能未启动）")
    except:
        pass
    
    # 输出结果
    print("\n检查结果:")
    for r in results:
        print(f"  {r}")
    
    print(f"\n整体状态: {'✅ 正常' if not issues else '⚠️ 发现异常'}")
    
    # 生成报告
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_file = REPORT_DIR / f"health_report_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
    report = [
        "# Hermes系统巡检报告",
        "",
        f"**巡检时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**系统状态**: {'✅ 正常' if not issues else '⚠️ 异常'}",
        "",
        "## 检查结果",
    ]
    for r in results:
        report.append(f"- {r}")
    
    if issues:
        report += [
            "",
            "## 异常详情",
        ]
        for issue in issues:
            report.append(f"- {issue}")
    
    report += [
        "",
        "---",
        f"*报告由 Hermes Ops Agent 自动生成*",
    ]
    report_file.write_text("\n".join(report), encoding="utf-8")
    print(f"\n报告已保存: {report_file}")
    
    # 异常时记录alerts
    if issues:
        ALERTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        alert = {
            "timestamp": datetime.now().isoformat(),
            "severity": "critical" if len(issues) > 2 else "warning",
            "issues": issues,
        }
        with open(ALERTS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(alert, ensure_ascii=False) + "\n")
    
    # 微信通知（有异常时）
    if issues:
        msg = f"🚨 Hermes系统巡检告警\n\n发现 {len(issues)} 项异常：\n"
        for i, issue in enumerate(issues, 1):
            msg += f"{i}. {issue}\n"
        msg += f"\n报告: {report_file.name}"
        print(f"\n发送微信通知...")
        notify_wechat(msg)
    else:
        print("\n✅ 系统正常，无需通知")
    
    return 0 if not issues else 1

if __name__ == "__main__":
    sys.exit(main())
