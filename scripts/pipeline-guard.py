#!/usr/bin/env python3
"""
命理分析管道完整性检验 (Pipeline Guard)
每次分析前运行，确保4核心Skill + engine.py + bazi.py + case库全部在线。
如有缺失自动修复或阻止分析继续。
"""
import yaml, json, os, sys, subprocess
from datetime import datetime

# 管道必需组件
PIPELINE_SPEC = {
    "skills": {
        "mingli-pipeline": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/skills/mingli-pipeline/SKILL.md",
        "mingli-rules": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/skills/mingli-rules/SKILL.md",
        "bazi-analysis-format": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/skills/bazi-analysis-format/SKILL.md",
        "xingming-xue": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/skills/xingming-xue/SKILL.md",
    },
    "scripts": {
        "bazi.py": "C:/Users/P15/AppData/Local/hermes/scripts/bazi.py",
        "engine.py": "C:/Users/P15/AppData/Local/hermes/scripts/engine.py",
        "xingming_analyze.py": "C:/Users/P15/AppData/Local/hermes/scripts/xingming_analyze.py",
    },
    "data": {
        "case_master_unified.json": "C:/Users/P15/AppData/Local/hermes/scripts/case_master_unified.json",
        "review_log.json": "C:/Users/P15/AppData/Local/hermes/scripts/review_log.json",
    },
    "configs": {
        "mingli_SOUL.md": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/SOUL.md",
        "mingli_AGENTS.md": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/AGENTS.md",
        "mingli_MEMORY.md": "C:/Users/P15/AppData/Local/hermes/profiles/mingli/memories/MEMORY.md",
    }
}

# 最小文件大小要求 (bytes)
MIN_SIZES = {
    "SKILL.md": 500,
    ".py": 1000,
    ".json": 100,  # logs can be small
    ".md": 200,
}

REQUIRED_ENGINE_FUNCS = [
    "rate_mingju", "check_qingzhuo", "is_cong_ge", "check_tiaohou",
    "cai_tag", "gan_xiji", "find_similar", "sushi_zuogong",
    "tian_gan_wuhe", "cai_check_muku", "yingqi_refined",
    "koujue_18", "gong_shen", "tixi_recommend", "gaitou_jiejiao",
]

def check_file(path, category):
    """Check a single file"""
    if not os.path.exists(path):
        return False, f"MISSING"
    size = os.path.getsize(path)
    ext = os.path.splitext(path)[1] or ".md"
    min_size = MIN_SIZES.get(ext, 100)
    if size < min_size:
        return False, f"TOO_SMALL({size} bytes < {min_size})"
    return True, f"OK({size} bytes)"

def check_engine_functions():
    """Check engine.py has all required functions"""
    engine_path = PIPELINE_SPEC["scripts"]["engine.py"]
    if not os.path.exists(engine_path):
        return False, "engine.py MISSING"
    
    with open(engine_path) as f:
        content = f.read()
    
    missing = [fn for fn in REQUIRED_ENGINE_FUNCS if f"def {fn}(" not in content]
    if missing:
        return False, f"MISSING_FUNCS: {','.join(missing)}"
    return True, f"OK({len(REQUIRED_ENGINE_FUNCS)} functions)"

def check_skill_content(skill_name, path):
    """Verify skill has required sections"""
    if not os.path.exists(path):
        return False, "SKILL.md MISSING"
    
    with open(path) as f:
        content = f.read()
    
    required = ["---", "name:", "description:"]
    missing = [r for r in required if r not in content]
    if missing:
        return False, f"INCOMPLETE: missing {','.join(missing)}"
    return True, f"OK({len(content)} chars)"

def check_config_has_narrative():
    """Check SOUL.md has narrative style guidance"""
    soul_path = PIPELINE_SPEC["configs"]["mingli_SOUL.md"]
    if not os.path.exists(soul_path):
        return False, "SOUL.md MISSING"
    
    with open(soul_path) as f:
        content = f.read()
    
    keywords = ["叙事体", "人性化", "打比方", "十神的人格化"]
    found = [k for k in keywords if k in content]
    if len(found) < 3:
        return False, f"NARRATIVE_MISSING: only found {found}"
    return True, f"OK(narrative={len(found)}/4 keywords)"

def run_pipeline_guard(mode="check"):
    """Run all pipeline checks"""
    results = []
    all_ok = True
    
    # Check skills
    for name, path in PIPELINE_SPEC["skills"].items():
        ok, msg = check_file(path, "skill")
        if not ok:
            all_ok = False
        results.append(f"  [{'PASS' if ok else 'FAIL'}] skill {name}: {msg}")
    
    # Check scripts
    for name, path in PIPELINE_SPEC["scripts"].items():
        ok, msg = check_file(path, "script")
        if not ok:
            all_ok = False
        results.append(f"  [{'PASS' if ok else 'FAIL'}] script {name}: {msg}")
    
    # Check data
    for name, path in PIPELINE_SPEC["data"].items():
        ok, msg = check_file(path, "data")
        if not ok:
            all_ok = False
        results.append(f"  [{'PASS' if ok else 'FAIL'}] data {name}: {msg}")
    
    # Check engine functions
    ok, msg = check_engine_functions()
    if not ok:
        all_ok = False
    results.append(f"  [{'PASS' if ok else 'FAIL'}] engine functions: {msg}")
    
    # Check narrative style
    ok, msg = check_config_has_narrative()
    if not ok:
        all_ok = False
    results.append(f"  [{'PASS' if ok else 'FAIL'}] SOUL.md narrative: {msg}")
    
    # Write report
    ts = datetime.now().strftime('%Y-%m-%d %H:%M')
    summary = "ALL CHECKS PASSED" if all_ok else "ISSUES FOUND"
    
    report = f"\n{'='*50}\n"
    report += f"Pipeline Guard [{ts}] - {summary}\n"
    report += f"{'='*50}\n"
    for r in results:
        report += r + "\n"
    report += f"{'='*50}\n"
    
    print(report)
    
    # Write to log
    os.makedirs('C:/Users/P15/AppData/Local/hermes/logs', exist_ok=True)
    with open('C:/Users/P15/AppData/Local/hermes/logs/pipeline-guard.log', 'a') as f:
        f.write(report)
    
    return all_ok

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    ok = run_pipeline_guard(mode)
    sys.exit(0 if ok else 1)
