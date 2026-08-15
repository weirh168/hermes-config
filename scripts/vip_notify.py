#!/usr/bin/env python3
"""检测 vip_codes.json 中待通知的验证码，输出到 stdout（供 cron 投递到店主微信）
带自动重试：投递可能被 iLink 限流拦截，所以不立即标记 notify=True，
而是记录尝试次数，每轮 cron 检查——若上次尝试超 150 秒且未满 3 次则重新输出重试。
无待通知 → 静默退出（cron no_agent 空输出不发送）
"""
import json, os, time, sys

CODES_PATH = "D:/懂你心声-api/vip_codes.json"

PLAN_LABELS = {"1m": "1个月会员", "3m": "3个月会员", "1y": "1年会员"}

MAX_ATTEMPTS = 3
RETRY_INTERVAL = 150  # 秒；投递失败后等这么久再重试（cron 每分钟跑一次）

def main():
    if not os.path.exists(CODES_PATH):
        return
    try:
        with open(CODES_PATH, encoding="utf-8") as f:
            codes = json.load(f)
    except (json.JSONDecodeError, OSError):
        return

    pending = []
    changed = False
    now = time.time()
    for code, rec in codes.items():
        if rec.get("notify"):
            continue  # 已确认通知（成功或放弃）
        if rec.get("expire", 0) < now:
            continue  # 过期不推

        attempts = rec.get("notify_attempts", 0)
        last = rec.get("last_attempt", 0)
        # 节流：距上次尝试不足 RETRY_INTERVAL 秒 → 本轮跳过（留给下轮）
        if attempts >= MAX_ATTEMPTS:
            rec["notify"] = True  # 3 次都没成功 → 放弃标记，避免无限重试
            changed = True
            continue
        if last and (now - last) < RETRY_INTERVAL:
            continue

        rec["notify_attempts"] = attempts + 1
        rec["last_attempt"] = now
        changed = True
        pending.append((code, rec))

    if changed:
        with open(CODES_PATH, "w", encoding="utf-8") as f:
            json.dump(codes, f, ensure_ascii=False, indent=2)

    if not pending:
        return

    lines = []
    for code, rec in pending:
        plan = PLAN_LABELS.get(rec.get("plan", ""), rec.get("plan", "会员"))
        phone = rec.get("phone", "")
        attempt_note = f"（第{rec.get('notify_attempts', 1)}次尝试）" if rec.get("notify_attempts", 0) > 1 else ""
        lines.append(f"🔑 新会员验证码：{code} {attempt_note}\n档位：{plan}\n会员手机号：{phone}\n有效期：30分钟，单次使用。转发给会员输入即可开通。")

    print("【懂你心声·会员验证码通知】\n\n" + "\n\n---\n\n".join(lines))

if __name__ == "__main__":
    main()
