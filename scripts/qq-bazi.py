#!/usr/bin/env python3

# ========== 命理私教智能体集成 ==========
import sys as _sys
from pathlib import Path as _Path
_TUTOR_DIR = _Path("C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor")
_sys.path.insert(0, str(_TUTOR_DIR))
try:
    from qq_integration import process_qq_message as _process_qq_message
    PRIVATE_TUTOR_AVAILABLE = True
except ImportError:
    PRIVATE_TUTOR_AVAILABLE = False
# ========================================

"""
QQ 八字会员测算系统
会员标识: QQ openid
会员等级: 1h(¥39/1小时) 1m(¥199/30天) 3m(¥199/90天) 1y(¥1199/365天)

用法:
  qq-bazi.py check <openid>              # 校验会员是否有效
  qq-bazi.py add <openid> <level> [note] # 管理员开通会员(按等级)
  qq-bazi.py query <openid>              # 查询会员详情
  qq-bazi.py levels                      # 列出会员等级
  qq-bazi.py pai <birth_str> <gender>    # 排盘
"""
import sys, os, json, datetime

BASE = "C:/Users/P15/AppData/Local/hermes"
MEMBERS_FILE = os.path.join(BASE, "qq_members.json")

# 店主 QQ openid (开通通知接收者)
OWNER_OPENID = "4CD8628635D9321C060AC560FF7690DE"

# 引擎路径
sys.path.insert(0, os.path.join(BASE, "profiles/weixin-bazi/scripts"))
sys.path.insert(0, os.path.join(BASE, "scripts"))

# ─────────────────────── 会员管理 ───────────────────────
def load_members():
    if os.path.exists(MEMBERS_FILE):
        with open(MEMBERS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"levels": {}, "members": {}, "settings": {}}

def save_members(data):
    with open(MEMBERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_level_duration(level_key, levels):
    """返回等级对应的时长(小时或天)"""
    lv = levels.get(level_key, {})
    if "duration_hours" in lv:
        return datetime.timedelta(hours=lv["duration_hours"])
    return datetime.timedelta(days=lv.get("duration_days", 0))

def check_member(openid):
    """校验会员是否有效(未过期)"""
    data = load_members()
    m = data.get("members", {}).get(openid)
    if not m:
        return False, "未开通会员"
    expire = m.get("expire", "")
    if not expire:
        return True, f"{data['levels'].get(m.get('level',''),{}).get('name','')}会员(永久)"
    try:
        exp = datetime.datetime.strptime(expire, "%Y-%m-%d %H:%M:%S")
        if exp < datetime.datetime.now():
            return False, f"会员已过期({expire[:10]})"
        level_name = data.get("levels", {}).get(m.get("level", ""), {}).get("name", "")
        return True, f"{level_name}会员有效至{expire[:10]}"
    except:
        return True, "已开通"

def add_member(openid, level_key, note=""):
    """管理员开通会员, 按等级设置时长和到期时间"""
    data = load_members()
    levels = data.get("levels", {})
    if level_key not in levels:
        return None, f"无效等级: {level_key} (可用: {', '.join(levels.keys())})"
    
    lv = levels[level_key]
    dur = get_level_duration(level_key, levels)
    now = datetime.datetime.now()
    expire = now + dur
    
    data.setdefault("members", {})[openid] = {
        "level": level_key,
        "start": now.strftime("%Y-%m-%d %H:%M:%S"),
        "expire": expire.strftime("%Y-%m-%d %H:%M:%S"),
        "note": note or f"{lv['name']}会员(¥{lv['price']})"
    }
    data.setdefault("settings", {})["updated_at"] = datetime.date.today().isoformat()
    save_members(data)
    return expire.strftime("%Y-%m-%d %H:%M:%S"), None

def query_member(openid):
    data = load_members()
    m = data.get("members", {}).get(openid)
    if not m:
        return "未开通会员"
    levels = data.get("levels", {})
    lv = levels.get(m.get("level"), {})
    return (f"等级: {lv.get('name','?')}({m.get('level')})\n"
            f"价格: ¥{lv.get('price','?')}\n"
            f"开通: {m.get('start','?')}\n"
            f"到期: {m.get('expire','永久')}")

def list_levels():
    data = load_members()
    lines = ["可用会员等级:"]
    for k, lv in data.get("levels", {}).items():
        dur = get_level_duration(k, data["levels"])
        dur_str = f"{int(dur.total_seconds()//3600)}小时" if dur.total_seconds() < 86400 else f"{int(dur.days)}天"
        lines.append(f"  {k}: {lv.get('name')} ¥{lv.get('price')} / {dur_str}")
    return "\n".join(lines)

# ─────────────────────── 排盘分析 ───────────────────────
def parse_birth(birth_str):
    parts = birth_str.replace("：", ":").replace("，", ",").split()
    if len(parts) < 2:
        return None
    date_parts = parts[0].split("-")
    if len(date_parts) != 3:
        return None
    try:
        y, m, d = int(date_parts[0]), int(date_parts[1]), int(date_parts[2])
    except:
        return None
    hour = 0; minute = 0
    time_part = parts[1]
    if ":" in time_part:
        hh, mm = time_part.split(":")
        hour, minute = int(hh), int(mm)
    else:
        hour = int(time_part)
    return y, m, d, hour, minute

def pai_bazi(birth_str):
    import bazi
    r = parse_birth(birth_str)
    if not r:
        return None, "生日格式错误，请用: 排盘 1990-1-1 8 男"
    y, m, d, hh, mm = r
    try:
        result = bazi.bazi_from_solar(y, m, d, hh, mm)
        bazi_str = f"{result[0]} {result[1]} {result[2]} {result[3]}"
        return bazi_str, None
    except Exception as e:
        return None, f"排盘失败: {e}"

# ─────────────────────── 主流程 ───────────────────────
def main():
    if len(sys.argv) < 2:
        print("用法: qq-bazi.py check|add|query|levels|pai ...")
        return
    cmd = sys.argv[1]

    if cmd == "check":
        ok, msg = check_member(sys.argv[2])
        print(f"{'OK' if ok else 'NO'}|{msg}")
    elif cmd == "add":
        openid = sys.argv[2]
        level = sys.argv[3] if len(sys.argv) > 3 else "1h"
        note = sys.argv[4] if len(sys.argv) > 4 else ""
        expire, err = add_member(openid, level, note)
        if err:
            print(f"ERROR|{err}")
        else:
            print(f"OK|已开通{level}会员, 到期: {expire}")
    elif cmd == "query":
        print(query_member(sys.argv[2]))
    elif cmd == "levels":
        print(list_levels())
    elif cmd == "pai":
        bazi_str, err = pai_bazi(sys.argv[2])
        if err:
            print(f"ERROR|{err}")
        else:
            print(f"BAZI|{bazi_str}")
    elif cmd == "service":
        # 判断某项服务是否对用户免费开放
        # 用法: service <openid> <项目>
        openid = sys.argv[2]
        service = sys.argv[3] if len(sys.argv) > 3 else ""
        ok, msg = check_member(openid)
        if ok:
            print(f"OK|会员, 全部服务可用")
            return
        # 非会员: 免费项 = 性格, 亲情
        free_items = ["性格", "亲情", "性格分析", "亲情分析"]
        if service in free_items or any(f in service for f in ["性格", "亲情"]):
            print(f"FREE|{service}可免费使用")
        else:
            print(f"LOCK|{service}需会员解锁")
    else:
        print(f"未知命令: {cmd}")

if __name__ == "__main__":
    main()
