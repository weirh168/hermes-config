#!/usr/bin/env python3
"""
命理视频自动发布 — 视频号 + 抖音 (Playwright版)
14:00出片后，自动发布到视频号和抖音

流程：
  1. 查找今日最新视频
  2. 生成标题+描述+标签
  3. 打开浏览器 → 登录（首次需扫码，cookie自动保存）
  4. 上传视频并发布

用法：
  python mingli-video-publish.py              # 自动发布今日视频到所有平台
  python mingli-video-publish.py --video xxx.mp4  # 指定视频
  python mingli-video-publish.py --dry-run         # 仅预览不发布
"""
import sys, os, json, asyncio, glob, re
from datetime import datetime
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("❌ 需要 playwright: pip install playwright && playwright install chromium")
    sys.exit(1)

VIDEO_DIR = "E:/课程/视频输出"
COOKIE_DIR = "C:/Users/P15/AppData/Local/hermes/scripts/.publish_cookies"
os.makedirs(COOKIE_DIR, exist_ok=True)

# ===== 发布平台配置 =====
PLATFORMS = {
    "视频号": {
        "url": "https://channels.weixin.qq.com/platform",
        "upload_url": "https://channels.weixin.qq.com/platform/post/create",
        "cookie_file": f"{COOKIE_DIR}/shipinhao.json",
    },
    "抖音": {
        "url": "https://creator.douyin.com",
        "upload_url": "https://creator.douyin.com/creator-micro/content/upload",
        "cookie_file": f"{COOKIE_DIR}/douyin.json",
    },
}

# ===== 标题生成 =====
def generate_publish_info(video_path):
    """根据视频文件名生成发布信息"""
    fname = os.path.basename(video_path)
    
    # 从文件名提取案例信息
    # 格式: 命理案例_1234_2026-07-22.mp4 或 人生感悟_2026-07-22.mp4
    
    default_title = f"每日命理案例 · {datetime.now().strftime('%Y-%m-%d')}"
    default_desc = "真实命例分析，带你了解传统文化的智慧。关注我，每天一个真实案例。"
    default_tags = "#国学 #八字 #传统文化 #命理案例"
    
    titles = {
        "命理案例": f"真实命例分析：一个值得深思的八字",
        "人生感悟": f"人生智慧：老祖宗的道理不过时",
        "命理知识": f"传统文化：一分钟了解八字",
    }
    
    descs = {
        "命理案例": "每天分析一个真实命例。八字不是迷信，是古人对人生规律的研究成果。关注我，一起学习传统文化。",
        "人生感悟": "古人的智慧，今天依然适用。每天一则人生感悟，陪你思考。",
        "命理知识": "用最简单的方式，讲最硬核的传统文化知识。每天一分钟，涨知识。",
    }
    
    # 匹配关键词
    used_title = default_title
    used_desc = default_desc
    for kw, t in titles.items():
        if kw in fname:
            used_title = t
            used_desc = descs.get(kw, default_desc)
            break
    
    return {
        "title": used_title,
        "desc": used_desc,
        "tags": default_tags,
        "video_path": os.path.abspath(video_path),
    }

def find_today_video():
    """查找今天最新的视频"""
    today = datetime.now().strftime("%Y-%m-%d")
    today_dir = f"{VIDEO_DIR}/{today}"
    if not os.path.isdir(today_dir):
        return None
    videos = sorted([f for f in os.listdir(today_dir) if f.endswith(".mp4")])
    if not videos:
        return None
    return os.path.join(today_dir, videos[-1])

async def publish_to_platform(platform_name, config, video_info, headless=False):
    """发布到单个平台"""
    print(f"\n{'='*50}")
    print(f"📤 发布到 {platform_name}")
    print(f"{'='*50}")
    
    cookie_file = config["cookie_file"]
    ctx = None
    
    try:
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=f"/tmp/playwright_{platform_name}",
                headless=headless,
                args=["--disable-blink-features=AutomationControlled"],
            )
            
            page = await ctx.new_page()
            
            # 加载已保存的cookie
            if os.path.exists(cookie_file):
                cookies = json.load(open(cookie_file))
                await ctx.add_cookies(cookies)
                print(f"  ✅ 已加载cookie ({len(cookies)}条)")
            
            # 导航到平台
            print(f"  🚀 打开 {platform_name}...")
            await page.goto(config["url"], wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # 检查是否需要登录
            need_login = False
            try:
                current_url = page.url
                if "login" in current_url.lower() or "passport" in current_url.lower():
                    need_login = True
            except:
                need_login = True
            
            if need_login:
                print(f"  ⚠️ 需要扫码登录 {platform_name}")
                print(f"  📱 请用手机扫描二维码...")
                # 保存当前页面截图（二维码可能在此页面）
                await page.screenshot(path=f"/tmp/{platform_name}_qr.png")
                
                # 等待登录完成（最多120秒）
                try:
                    await page.wait_for_url(
                        lambda url: "login" not in url.lower() and "passport" not in url.lower(),
                        timeout=120000
                    )
                    print(f"  ✅ 登录成功")
                except:
                    print(f"  ❌ 登录超时，跳过 {platform_name}")
                    return False
                
                # 保存cookie
                cookies = await ctx.cookies()
                with open(cookie_file, "w") as f:
                    json.dump(cookies, f)
                print(f"  💾 cookie已保存")
            
            # 导航到上传页面
            print(f"  📤 前往发布页面...")
            await page.goto(config["upload_url"], wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # 上传视频（各平台选择文件方式不同，这里用通用方法）
            file_input = await page.query_selector('input[type="file"]')
            if file_input:
                print(f"  📁 上传视频: {os.path.basename(video_info['video_path'])}")
                await file_input.set_input_files(video_info["video_path"])
                print(f"  ✅ 上传中...")
                # 等待上传完成（各平台进度条不同，给足时间）
                await asyncio.sleep(15)
            
            # 填写标题和描述
            title_input = await page.query_selector('[placeholder*="标题"], [placeholder*="title"], .title-input input, input[name="title"]')
            if title_input:
                await title_input.fill("")
                await title_input.fill(video_info["title"])
                print(f"  ✅ 已填写标题: {video_info['title']}")
            
            desc_input = await page.query_selector('[placeholder*="描述"], [placeholder*="简介"], textarea')
            if desc_input:
                await desc_input.fill("")
                await desc_input.fill(video_info["desc"] + "\n" + video_info["tags"])
                print(f"  ✅ 已填写描述")
            
            # 截图保存现场（供用户检查）
            await page.screenshot(path=f"/tmp/{platform_name}_ready.png")
            print(f"  📸 待发布状态截图: /tmp/{platform_name}_ready.png")
            
            # 尝试点击发布按钮
            publish_btn = await page.query_selector('[text*="发布"], button:has-text("发布"), [class*="publish"]')
            if publish_btn:
                await publish_btn.click()
                print(f"  ✅ 已点击发布按钮")
                await asyncio.sleep(5)
                await page.screenshot(path=f"/tmp/{platform_name}_published.png")
            else:
                print(f"  ⚠️ 未找到发布按钮，请手动检查页面")
            
            print(f"  ✅ {platform_name} 发布流程完成")
            return True
    
    except Exception as e:
        print(f"  ❌ {platform_name} 异常: {e}")
        return False
    finally:
        if ctx:
            await ctx.close()

async def main():
    dry_run = "--dry-run" in sys.argv
    specific_video = None
    
    for i, a in enumerate(sys.argv[1:]):
        if a == "--video" and i+1 < len(sys.argv)-1:
            specific_video = sys.argv[i+2]
    
    # 查找视频
    if specific_video:
        video_path = specific_video
    else:
        video_path = find_today_video()
    
    if not video_path or not os.path.exists(video_path):
        print(f"❌ 未找到今日视频")
        print(f"   预期位置: {VIDEO_DIR}/{datetime.now().strftime('%Y-%m-%d')}/")
        sys.exit(1)
    
    video_size_mb = os.path.getsize(video_path) / 1024 / 1024
    video_info = generate_publish_info(video_path)
    
    print(f"\n📊 待发布视频")
    print(f"  📁 {os.path.basename(video_path)} ({video_size_mb:.1f}MB)")
    print(f"  📝 标题: {video_info['title']}")
    print(f"  📝 描述: {video_info['desc']}")
    print(f"  🏷️ 标签: {video_info['tags']}")
    
    if dry_run:
        print(f"\n🏁 Dry-run 模式，不发布")
        return
    
    # 发布到各平台
    for platform_name, config in PLATFORMS.items():
        await publish_to_platform(platform_name, config, video_info)
        await asyncio.sleep(5)
    
    print(f"\n{'='*50}")
    print(f"🏁 发布任务完成")
    print(f"{'='*50}")

if __name__ == "__main__":
    asyncio.run(main())
