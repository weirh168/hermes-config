#!/usr/bin/env python3
"""下载 Obsidian 社区插件并安装到 vault"""
import json, os, zipfile, io, urllib.request, sys

VAULT = r"E:/课程"
PLUGINS_DIR = os.path.join(VAULT, ".obsidian", "plugins")

plugins = {
    "templater-obsidian": "SilentVoid13/Templater",
    "dataview": "blacksmithgu/obsidian-dataview",
    "quickadd": "chhoumann/quickadd",
    "obsidian-calendar-plugin": "liamcain/obsidian-calendar-plugin",
    "obsidian-linter": "platers/obsidian-linter",
    "obsidian-mp-publisher": "joeytoday/obsidian-mp-publisher",
}

def get_latest_release(repo):
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": "obsidian-setup"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"  ⚠ 获取 {repo} 失败: {e}")
        return None

def download_zip(url, dest_dir):
    """下载 zip 并解压到目标目录"""
    req = urllib.request.Request(url, headers={"User-Agent": "obsidian-setup"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        z = zipfile.ZipFile(io.BytesIO(data))
        z.extractall(dest_dir)
        return True
    except Exception as e:
        print(f"  ⚠ 下载/解压失败: {e}")
        return False

for plugin_id, repo in plugins.items():
    dest = os.path.join(PLUGINS_DIR, plugin_id)
    if os.path.exists(os.path.join(dest, "main.js")):
        print(f"  ✅ {plugin_id} 已存在，跳过")
        continue

    print(f"  ↓ {plugin_id} ({repo})...", end=" ", flush=True)
    release = get_latest_release(repo)
    if not release:
        # 试试直接拉 main 分支的 main.js
        os.makedirs(dest, exist_ok=True)
        base_url = f"https://raw.githubusercontent.com/{repo}/master"
        success = True
        for f in ["manifest.json", "main.js", "styles.css"]:
            url = f"{base_url}/{f}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "obsidian-setup"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                with open(os.path.join(dest, f), "wb") as fh:
                    fh.write(data)
            except:
                if f in ("manifest.json", "main.js"):
                    success = False
        if success:
            print("✅ (main branch)")
        else:
            print("❌ 下载失败")
            import shutil
            shutil.rmtree(dest, ignore_errors=True)
        continue

    # 找 zip 资产
    assets = release.get("assets", [])
    zip_asset = None
    for a in assets:
        if a["name"].endswith(".zip"):
            zip_asset = a
            break

    if zip_asset:
        os.makedirs(dest, exist_ok=True)
        if download_zip(zip_asset["browser_download_url"], dest):
            print("✅ (release zip)")
        else:
            print("❌")
    else:
        # 没有 zip 资产，可能是单文件结构
        os.makedirs(dest, exist_ok=True)
        base_url = f"https://raw.githubusercontent.com/{repo}/master"
        success = True
        for f in ["manifest.json", "main.js", "styles.css"]:
            url = f"{base_url}/{f}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "obsidian-setup"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                with open(os.path.join(dest, f), "wb") as fh:
                    fh.write(data)
            except:
                if f in ("manifest.json", "main.js"):
                    success = False
        if success:
            print("✅ (main branch)")
        else:
            print("❌ 下载失败")
            import shutil
            shutil.rmtree(dest, ignore_errors=True)

# 更新 community-plugins.json
cp_path = os.path.join(VAULT, ".obsidian", "community-plugins.json")
installed = list(plugins.keys())
if os.path.exists(cp_path):
    try:
        existing = json.load(open(cp_path))
        installed = existing + [p for p in installed if p not in existing]
    except:
        pass
with open(cp_path, "w") as f:
    json.dump(installed, f, indent=2)
print(f"\n📝 community-plugins.json 已更新: {len(installed)} 个插件")
