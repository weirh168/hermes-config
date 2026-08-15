#!/usr/bin/env python3
"""
多平台视频下载工具
支持: 抖音/TikTok/B站/YouTube/Instagram/Twitter/微博
用法: python video-download.py <分享链接>
"""
import subprocess, sys, os

YTDL = ["python3", "-m", "yt_dlp"]

def download(url, output_dir="E:/课程/视频输出/下载素材"):
    os.makedirs(output_dir, exist_ok=True)
    print(f"📥 下载: {url}")
    
    # 自动使用Edge cookie
    cookie_args = ["--cookies-from-browser", "edge"] if os.path.exists(os.path.expanduser("~/.config/microsoft-edge/Default/Cookies")) else []
    
    cmd = YTDL + cookie_args + [
        "-o", f"{output_dir}/%(title)s_%(id)s.%(ext)s",
        "--no-playlist",
        "--print", "after_move:%(filepath)s",
        url
    ]
    
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            path = r.stdout.strip().split('\n')[-1] if r.stdout.strip() else "下载完成"
            print(f'✅ {path}')
            return path
        else:
            print(f'❌ 失败: {r.stderr[:200]}')
            return None
    except Exception as e:
        print(f'❌ 异常: {str(e)[:80]}')
        return None

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python video-download.py <分享链接>")
        sys.exit(1)
    
    result = download(sys.argv[1])
    if result:
        print(f"\n📁 {result}")
