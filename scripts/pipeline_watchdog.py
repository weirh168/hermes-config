#!/usr/bin/env python3
"""全流程看门狗 — 监控三智能体8步写作流程执行"""
import subprocess, json, os, time
from datetime import datetime

LOG_DIR = "C:/Users/P15/AppData/Local/hermes/cron/output"
WATCHDOG_LOG = os.path.join(LOG_DIR, "pipeline_watchdog.json")
os.makedirs(LOG_DIR, exist_ok=True)

# 各智能体流程定义
PIPELINES = {
    "fengshui": {
        "profile": "fengshui",
        "steps": [
            ("选题", "知识库检索", "热点调研", "写稿", "5触点检查", "AI配图", "违禁词检查", "打包"),
        ],
        "kb": "E:/课程/国学风水知识库",
        "output": "E:/课程/每日内容",
        "model": "agnes-2.5-flash"
    },
    "sauerkraut": {
        "profile": "sauerkraut",
        "steps": [
            ("选题", "知识库检索", "热点调研", "写稿", "5触点检查", "AI配图", "违禁词检查", "打包"),
        ],
        "kb": "E:/课程/知识库",
        "output": "E:/课程/每日内容",
        "model": "deepseek-v4-flash"
    },
    "mingli": {
        "profile": "mingli",
        "steps": [
            ("选题", "知识库检索", "热点调研", "写稿", "5触点检查", "AI配图", "违禁词检查", "打包"),
        ],
        "kb": "E:/课程/命理知识库",
        "output": "E:/课程/每日内容",
        "model": "agnes-2.5-flash"
    }
}

def check_kb_health():
    """检查知识库状态"""
    results = {}
    for name, cfg in PIPELINES.items():
        kb = cfg["kb"]
        if os.path.exists(kb):
            files = sum(len(files) for _,_,files in os.walk(kb))
            size = sum(os.path.getsize(os.path.join(dp,f)) for dp,_,files in os.walk(kb) for f in files) // 1024 // 1024
            results[name] = {"kb_files": files, "kb_size_mb": size, "healthy": True}
        else:
            results[name] = {"kb_files": 0, "kb_size_mb": 0, "healthy": False}
    return results

def check_today_output():
    """检查今日是否有产出"""
    today = datetime.now().strftime("%Y-%m-%d")
    out_dir = f"E:/课程/每日内容/{today}"
    if os.path.exists(out_dir):
        files = [f for f in os.listdir(out_dir) if f.endswith((".md", ".docx"))]
        return {"has_output": len(files) > 0, "files": files, "count": len(files)}
    return {"has_output": False, "files": [], "count": 0}

def main():
    print(f"🔍 全流程看门狗 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*50}")
    
    # 1. 检查知识库健康
    print("\n📚 知识库状态:")
    kb_status = check_kb_health()
    for name, status in kb_status.items():
        icon = "✅" if status["healthy"] else "❌"
        print(f"  {icon} {name}: {status['kb_files']}文件, {status['kb_size_mb']}MB")
    
    # 2. 检查今日产出
    print("\n📝 今日产出:")
    output = check_today_output()
    if output["has_output"]:
        print(f"  ✅ {output['count']}个文件")
        for f in output["files"]:
            print(f"    - {f}")
    else:
        print("  ⏳ 今日尚无产出")
    
    # 3. 检查各智能体配置完整性
    print("\n🔧 配置检查:")
    for name, cfg in PIPELINES.items():
        issues = []
        profile_dir = f"C:/Users/P15/AppData/Local/hermes/profiles/{cfg['profile']}"
        if not os.path.exists(profile_dir):
            issues.append("profile目录缺失")
        if not os.path.exists(cfg["kb"]):
            issues.append("知识库缺失")
        config_file = f"{profile_dir}/config.yaml"
        if os.path.exists(config_file):
            with open(config_file) as f:
                content = f.read()
            if cfg["model"] not in content:
                issues.append(f"模型配置可能不对(期望{cfg['model']})")
        status = "✅" if not issues else "❌"
        print(f"  {status} {name}: {', '.join(issues) if issues else '正常'}")
    
    # 4. 保存状态
    report = {
        "time": datetime.now().isoformat(),
        "kb_status": kb_status,
        "today_output": output,
    }
    with open(WATCHDOG_LOG, "w") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ 看门狗本轮完成")

if __name__ == "__main__":
    main()
