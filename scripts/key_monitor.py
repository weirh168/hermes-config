#!/usr/bin/env python3
"""Key monitor v2 - scans .env + all independent key files. Alert only, no rollback."""
import os, hashlib, json
from datetime import datetime
from pathlib import Path

BASE = 'C:/Users/P15/AppData/Local/hermes'
KEY_FILES = [f'{BASE}/.env', f'{BASE}/deepseek.env', f'{BASE}/agnes.env',
             f'{BASE}/kimi.env', f'{BASE}/dashscope.env', f'{BASE}/doubao.env']
SNAP = f'{BASE}/scripts/.key_snapshot.json'
LOG = f'{BASE}/scripts/key_monitor.log'

def log(msg):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(LOG, 'a') as f: f.write(f'[{ts}] {msg}\n')

def scan():
    snap = {}
    for kf in KEY_FILES:
        if not os.path.exists(kf): continue
        with open(kf) as f:
            keys = {}
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'): continue
                if '=' in line:
                    k, v = line.split('=', 1)
                    k, v = k.strip(), v.strip().strip('"').strip("'")
                else:
                    v = line.strip().strip('"').strip("'")
                    k = Path(kf).stem.upper() + '_KEY'
                if len(v) > 8:
                    keys[k] = hashlib.md5(v.encode()).hexdigest()
            if keys: snap[kf] = keys
    return snap

def check():
    old = {}
    if os.path.exists(SNAP):
        with open(SNAP) as f: old = json.load(f)
    new = scan()
    if not old:
        with open(SNAP, 'w') as f: json.dump(new, f, indent=2)
        total = sum(len(v) for v in new.values())
        log(f'OK: snapshot {total} keys {len(new)} files'); return
    changes = []
    for kf in set(list(old) + list(new)):
        fn = os.path.basename(kf)
        ok = old.get(kf, {})
        nk = new.get(kf, {})
        if not os.path.exists(kf):
            if ok: changes.append(f'missing: [{fn}]')
            continue
        for k, oh in ok.items():
            if k not in nk: changes.append(f'removed: [{fn}] {k}')
            elif nk[k] != oh: changes.append(f'changed: [{fn}] {k}')
        for k in nk:
            if k not in ok: changes.append(f'new: [{fn}] {k}')
    if changes:
        msg = '\n'.join(changes)
        log(f'WARN:\n{msg}')
        print(f'key change:\n{msg}')
        print('(no rollback)')
        with open(SNAP, 'w') as f: json.dump(new, f, indent=2)
    else:
        total = sum(len(v) for v in new.values())
        log(f'OK: {total} keys intact')
        print(f'OK: {total} keys')

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        new = scan()
        with open(SNAP, 'w') as f: json.dump(new, f, indent=2)
        total = sum(len(v) for v in new.values())
        print(f'init: {total} keys {len(new)} files')
    else:
        check()
