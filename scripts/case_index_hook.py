#!/usr/bin/env python3
"""
案例采集后处理钩子 —— 每日案例采集后自动提取八字+结构化灌入索引
由每日采集cron调用：python case_index_hook.py <目录>

用法:
  python case_index_hook.py E:/课程/福运堂知识库/02_八字命理/新采集/
  python case_index_hook.py                     # 扫描所有案例库目录
  python case_index_hook.py --check             # 检查索引质量+统计
  python case_index_hook.py --backup            # 备份索引
"""
import sys, os, json, subprocess, glob
from datetime import datetime

SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
INDEX_PATH = os.path.join(SCRIPTS, "case_index.json")

# 所有案例库目录（采集后自动扫描）
CASE_DIRS = [
    "E:/课程/福运堂知识库/02_八字命理/历代命例库",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库2_文人名臣",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库3_近代人物",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库4_现当代名人",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库5_古籍民间",
    "E:/课程/福运堂知识库/02_八字命理/历代命例库6_原始案例精编",
    "E:/课程/福运堂知识库/02_八字命理/BlindSchool",
]


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


def run_scan(directory):
    """扫描单个目录"""
    log(f"扫描 {directory}...")
    r = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "case_pipeline.py"), "scan", directory],
        capture_output=True, text=True, timeout=120
    )
    for line in r.stdout.split("\n"):
        if "扫描:" in line or "提取:" in line:
            log(f"  {line.strip()}")
    return r.returncode == 0


def run_merge():
    """合并最新扫描结果"""
    log("合并到索引...")
    r = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "case_pipeline.py"), "merge"],
        capture_output=True, text=True, timeout=30
    )
    for line in r.stdout.split("\n"):
        if "新增:" in line or "总计:" in line or "来源分布" in line or ":" in line:
            log(f"  {line.strip()}")
    return r.returncode == 0


def backup_index():
    """备份索引到知识库"""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = f"E:/课程/命理知识库/00_索引备份/case_index_{ts}.json"
    os.makedirs(os.path.dirname(bak), exist_ok=True)
    import shutil
    shutil.copy2(INDEX_PATH, bak)
    size_kb = os.path.getsize(bak) / 1024
    log(f"备份完成: {bak} ({size_kb:.0f}KB)")
    return bak


def check_index():
    """检查索引质量"""
    idx = json.load(open(INDEX_PATH, encoding="utf-8"))
    
    # 统计
    bazi_count = {}
    for e in idx:
        b = e.get("bazi", "")
        bazi_count[b] = bazi_count.get(b, 0) + 1
    
    dupes = {k:v for k,v in bazi_count.items() if v > 1}
    
    sources = {}
    for e in idx:
        s = e.get("source", "未知")
        sources[s] = sources.get(s, 0) + 1
    
    print(f"\n📊 case_index.json 质量报告")
    print(f"{'='*40}")
    print(f"  总条数:    {len(idx)}")
    print(f"  重复八字:  {len(dupes)} 组")
    print(f"  来源数:    {len(sources)}")
    print(f"\n来源分布:")
    for s, c in sorted(sources.items(), key=lambda x:-x[1])[:15]:
        print(f"  {s or '未知'}: {c}")


def main():
    if len(sys.argv) > 1:
        mode = sys.argv[1]
    else:
        mode = "scan_all"
    
    if mode == "--check":
        check_index()
    
    elif mode == "--backup":
        backup_index()
    
    elif mode == "scan_all" or (mode.startswith("/") or mode.startswith("E:")):
        # 扫描指定目录或全部
        if mode.startswith("/") or mode.startswith("E:"):
            dirs = [mode]
        else:
            dirs = CASE_DIRS
        
        for d in dirs:
            if os.path.isdir(d):
                run_scan(d)
        
        run_merge()
        backup_index()
        
        log(f"✅ 案例索引更新完成")
    
    else:
        # 默认：扫描到新内容
        log("案例后处理钩子启动")
        for d in CASE_DIRS:
            if os.path.isdir(d):
                run_scan(d)
        
        run_merge()
        log(f"✅ 完成")


if __name__ == "__main__":
    main()
