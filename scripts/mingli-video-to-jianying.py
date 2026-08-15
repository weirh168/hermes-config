#!/usr/bin/env python3
"""
荣浩说易 · 剪映自动成片触发脚本
流程： 取最新文章 → 复制到 Windows 临时目录 → 触发 AHK → 剪映自动生成导出
"""

import os, shutil, subprocess, sys, re

# ── 配置 ──
GENERATED_DIR = "E:/课程/命理知识库/01_文案素材"
WSL_SCRIPTS = "C:/Users/P15/AppData/Local/hermes/scripts"
AHK_SCRIPT = "C:\\Users\\P15\\AppData\\Local\\Temp\\jy_auto_video.ahk"
WIN_ARTICLE = "C:\\Users\\P15\\AppData\\Local\\Temp\\jy_article.txt"
WIN_IMG_DIR = "C:\\Users\\P15\\AppData\\Local\\Temp\\jy_images\\"

def get_latest_article():
    """获取最新的 .md 文章"""
    files = [f for f in os.listdir(GENERATED_DIR) if f.endswith('.md') and not f.startswith('_')]
    files.sort(key=lambda f: os.path.getmtime(os.path.join(GENERATED_DIR, f)), reverse=True)
    if not files:
        print("❌ 未找到文章文件")
        return None
    return os.path.join(GENERATED_DIR, files[0])

def clean_article_for_video(md_path):
    """把 .md 转为剪映可用的纯文本（去markdown标记）"""
    with open(md_path, encoding='utf-8') as f:
        text = f.read()
    # 去掉标题标记
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # 去掉图片标记
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    # 去掉链接
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    # 去掉加粗
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    # 去掉分割线
    text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
    # 去掉引用
    text = re.sub(r'^>\s+', '', text, flags=re.MULTILINE)
    # 合并多余空行
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def copy_to_windows(article_text):
    """复制文章到 Windows 临时目录"""
    # 用 PowerShell 写入 Windows 文件系统
    script = f'''
    $content = @"
{article_text}
"@
    $content | Out-File -FilePath "{WIN_ARTICLE}" -Encoding UTF8
    '''
    r = subprocess.run(["powershell.exe", "-Command", script], capture_output=True, text=True, timeout=10)
    if os.name == 'posix' and r.returncode == 0:
        # 也直接写入（WSL 直接写 /mnt/ 跨文件系统可能有问题）
        with open("/tmp/jy_article.txt", 'w', encoding='utf-8') as f:
            f.write(article_text)
    print(f"  ✅ 文案已写入: {WIN_ARTICLE}")
    return True

def copy_ahk_script():
    """把 AHK 脚本复制到 Windows"""
    src = os.path.join(WSL_SCRIPTS, "jianying_text_to_video.ahk")
    dest = "C:/Users/P15/AppData/Local/Temp/jy_auto_video.ahk"
    shutil.copy2(src, dest)
    print(f"  ✅ AHK 脚本已复制: {dest}")
    return dest

def trigger_ahk(ahk_wsl_path):
    """触发 AHK 运行剪映"""
    ahk_win_path = ahk_wsl_path.replace("C:/", "C:\\").replace("/", "\\")
    cmd = [
        "powershell.exe",
        "-Command",
        f"Start-Process -FilePath 'C:\\Users\\P15\\AppData\\Local\\AutoHotkey\\AutoHotkey64.exe' " +
        f"-ArgumentList '{ahk_win_path}' -WindowStyle Normal"
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
    print(f"  ✅ AHK 已触发")
    print(f"  ⏳ 等待剪映生成中...（约2分钟）")
    return True

def main():
    print("=" * 50)
    print("荣浩说易 · 剪映自动成片")
    print("=" * 50)
    
    # 1. 获取最新文章
    print("\n📄 获取最新文章...")
    md_path = get_latest_article()
    if not md_path:
        sys.exit(1)
    print(f"  📄 {os.path.basename(md_path)}")
    
    # 2. 清理为剪映格式
    print("\n✂️  清理文案...")
    article = clean_article_for_video(md_path)
    print(f"  ✅ {len(article)} 字")
    
    # 3. 复制到 Windows
    print("\n📤 复制到 Windows...")
    copy_to_windows(article)
    
    # 4. 复制 AHK 脚本
    print("\n⚙️  复制 AHK 脚本...")
    ahk_path = copy_ahk_script()
    
    # 5. 触发剪映
    print("\n🎬 触发剪映...")
    trigger_ahk(ahk_path)
    
    print("\n" + "=" * 50)
    print("✅ 流程已触发！")
    print("  剪映将自动：")
    print("    1. 启动")
    print("    2. 图文成片")
    print("    3. 粘贴文案")
    print("    4. 生成视频")
    print("    5. 导出")
    print(f"  导出位置: C:\\Users\\P15\\Videos\\荣浩说易\\")
    print("=" * 50)


if __name__ == "__main__":
    main()
