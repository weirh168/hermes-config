#!/usr/bin/env python3
"""创建Junction点并迁移profiles到D盘"""
import os
import subprocess
import shutil

HERMES_HOME = 'C:/Users/P15/AppData/Local/hermes/profiles'
D_DIR = 'D:/hermes-profiles'

profiles = ['mingli', 'fengshui', 'marketing']

for p in profiles:
    src = os.path.join(HERMES_HOME, p)
    dst = os.path.join(D_DIR, p)
    
    print(f"\n处理 {p}...")
    
    # 检查是否是junction
    is_junction = False
    try:
        result = subprocess.run(['fsutil', 'reparsepoint', 'query', src], 
                              capture_output=True, text=True)
        if 'JUNCTION' in result.stdout or 'Symlink' in result.stdout:
            is_junction = True
            print(f"  ✓ 已是junction，跳过")
            continue
    except:
        pass
    
    if not os.path.exists(dst):
        print(f"  ✗ D盘路径不存在")
        continue
    
    # 保存C盘运行时的目录
    runtime_dirs = []
    for d in ['audio_cache', 'cron', 'hooks', 'image_cache', 'logs']:
        d_path = os.path.join(src, d)
        if os.path.exists(d_path):
            runtime_dirs.append(d)
    
    # 备份C盘目录名到临时位置
    temp_backup = os.path.join(HERMES_HOME, f'.tmp_{p}_backup')
    os.makedirs(temp_backup, exist_ok=True)
    
    # 移动C盘的运行时目录到备份
    for d in runtime_dirs:
        d_path = os.path.join(src, d)
        if os.path.exists(d_path):
            dest_d = os.path.join(temp_backup, d)
            shutil.move(d_path, dest_d)
            print(f"  备份 {d} -> 临时目录")
    
    # 删除C盘原目录
    try:
        shutil.rmtree(src)
        print(f"  ✓ 删除C盘原目录")
    except Exception as e:
        print(f"  ✗ 删除失败: {e}")
        # 恢复备份
        for d in runtime_dirs:
            backup_d = os.path.join(temp_backup, d)
            if os.path.exists(backup_d):
                shutil.move(backup_d, os.path.join(src, d))
        shutil.rmtree(temp_backup, ignore_errors=True)
        continue
    
    # 创建junction
    try:
        # Windows junction: mklink /J <junction> <target>
        result = subprocess.run(
            ['cmd', '/c', 'mklink', '/J', src, dst],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            print(f"  ✓ 创建junction: {src} -> {dst}")
        else:
            print(f"  ✗ 创建失败: {result.stderr}")
            # 恢复
            shutil.copytree(dst, src)
            shutil.rmtree(temp_backup, ignore_errors=True)
            continue
    except Exception as e:
        print(f"  ✗ 创建junction异常: {e}")
        # 恢复
        shutil.copytree(dst, src)
        shutil.rmtree(temp_backup, ignore_errors=True)
        continue
    
    # 恢复运行时目录
    for d in runtime_dirs:
        backup_d = os.path.join(temp_backup, d)
        if os.path.exists(backup_d):
            dest_d = os.path.join(src, d)
            shutil.move(backup_d, dest_d)
            print(f"  ✓ 恢复 {d}")
    
    # 清理临时目录
    shutil.rmtree(temp_backup, ignore_errors=True)

print("\n完成！")
