#!/usr/bin/env python3
"""
Firecrawl搜索 + 文章下载 自动化脚本（免Key）
用法:
  python3 article_downloader.py "搜索关键词" [选项]

选项:
  --count N      返回结果数 (默认 5)
  --output DIR   保存目录 (默认 ./下载文章)
  --no-download  只搜索不下载

示例:
  python3 article_downloader.py "客厅风水财位"
  python3 article_downloader.py "厨房风水禁忌" --count 10
  python3 article_downloader.py "卧室床位" --no-download
"""

import sys, os, re, json, time
import requests
from datetime import datetime
from urllib.parse import urlparse

# ============ 配置 ============
FIRECRAWL_URL = "https://api.firecrawl.dev/v1/search"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
HEADERS = {"User-Agent": UA, "Content-Type": "application/json"}
DOWNLOAD_DIR = "./下载文章"
MAX_RESULTS = 5

# ============ 可访问中文站点白名单 ============
WHITELIST_DOMAINS = [
    # 综合资讯
    "sohu.com", "163.com", "qq.com", "toutiao.com", "thepaper.cn",
    "jiemian.com", "yicai.com", "caixin.com", "xinhuanet.com",
    "people.com.cn", "chinanews.com", "cctv.com", "china.com.cn",
    "gmw.cn", "youth.cn", "cyol.com", "ce.cn", "cnr.cn",
    "huanqiu.com", "guancha.cn", "observer.com", "ifeng.com",
    "china.org.cn", "chinanews.cn", "cnwest.com", "dagongshi.com",
    "takungpao.com", "wenweipo.com", "rfi.fr", "bbc.com",
    # 博客/专栏
    "zhihu.com", "zhuanlan.zhihu.com", "jianshu.com", "csdn.net",
    "cnblogs.com", "oschina.net", "segmentfault.com", "blog.csdn.net",
    "blog.sina.com.cn", "blog.163.com", "blogchina.com",
    # 百科/知识
    "baike.baidu.com", "zh.wikipedia.org", "baike.baidu.com",
    "wikihow.com",
    # 房产/家居
    "fang.com", "m.fang.com", "leju.com", "anjuke.com", "lianjia.com",
    "zhongjie.com", "haozu.com", "tujia.com", "mytophome.com",
    "home.fang.com", "jiaju.sina.com.cn", "jiaju.qq.com",
    # 自媒体/内容平台
    "baijiahao.baidu.com", "k.sina.com.cn", "mp.weixin.qq.com",
    "weibo.com", "t.qq.com", "toutiao.com", "daydaynews.cc",
    "sohu.com/a/", "3g.163.com", "m.163.com",
    # 装修/设计
    "junpindesign.com", "zhongzhuang.com", "to8to.com",
    "shejiben.com", "cool-de.com", "m.to8to.com", "xiaoguotu.com",
    # 科技/财经
    "36kr.com", "huxiu.com", "eastmoney.com", "10jqka.com.cn",
    "stockstar.com", "p5w.net", "cnstock.com", "stcn.com",
    "zqrb.cn", "nbd.com.cn", "bbtnews.com.cn", "d1net.com",
    "leiphone.com", "ithome.com", "solidot.org", "infoq.cn",
    "geekpark.net", "pingwest.com",
    # 健康/生活
    "health.people.com.cn", "jkb.com.cn", "haodf.com", "dxy.cn",
    "youlai.cn", "myzaker.com", "kanzhun.com",
    # 教育/学术
    "edu.qq.com", "edu.sina.com.cn", "gaokao.com", "eol.cn",
    "cnki.net", "wanfangdata.com.cn", "cqvip.com",
    # 法律/政府
    "gov.cn", "court.gov.cn", "pkulaw.com", "chinalawinfo.com",
    # 娱乐/体育
    "ent.163.com", "ent.sina.com.cn", "sports.sina.com.cn",
    "hupu.com", "dongqiudi.com", "zhangqiu.com",
    # 地方站点
    "rednet.cn", "southcn.com", "dayoo.com", "yunnan.cn",
    "hsw.cn", "dazhe.cn", "cqnews.net", "shanghai.gov.cn",
    "bjnews.com.cn", "xinmin.cn", "dfdaily.com", "whb.cn",
    # 海外中文
    "epochtimes.com", "soundofhope.org", "rfa.org", "voachinese.com",
    "dw.com", "bostonese.com", "huaren.us",
]


# ============ 搜索 ============
def firecrawl_search(query, count=MAX_RESULTS):
    """Firecrawl v1 免Key搜索"""
    payload = {"query": query, "limit": min(count, 10)}
    try:
        r = requests.post(FIRECRAWL_URL, json=payload, headers={"Content-Type": "application/json"}, timeout=15)
        data = r.json()
        if data.get("success"):
            return data.get("data", [])
        else:
            print(f"⚠️ 搜索失败: {data.get('error', '未知错误')}")
            return []
    except Exception as e:
        print(f"❌ 搜索异常: {e}")
        return []


def is_downloadable(url):
    """判断URL是否可下载"""
    domain = urlparse(url).netloc.lower().replace("www.", "")
    for wl in WHITELIST_DOMAINS:
        if wl in domain:
            return True
    return False


# ============ 下载 ============
def download_article(url):
    """下载文章内容"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if r.status_code != 200 or len(r.text) < 1000:
            return None, "内容不足或无法访问"
        
        text = r.text
        
        # 提取标题
        title = "无标题"
        title_m = re.search(r'<title>(.*?)</title>', text, re.DOTALL)
        if title_m:
            title = title_m.group(1).strip()
            # 清理标题
            title = re.sub(r'[\\/:*?"<>|]', ' ', title)
            title = title[:80]
        
        # 简单提取正文（去除HTML标签）
        body = text
        
        # 尝试提取文章正文区域
        content_patterns = [
            r'<article[^>]*>(.*?)</article>',
            r'class="article[^"]*"(.*?)</div>',
            r'class="content[^"]*"(.*?)</div>',
            r'class="post[^"]*"(.*?)</div>',
            r'id="article[^"]*"(.*?)</div>',
            r'id="content[^"]*"(.*?)</div>',
            r'class="rich_media_content[^"]*"(.*?)</div>',
        ]
        
        extracted = ""
        for pat in content_patterns:
            m = re.search(pat, text, re.DOTALL | re.IGNORECASE)
            if m:
                extracted = m.group(1)
                break
        
        if extracted:
            body = extracted
        
        # 去除HTML标签
        body = re.sub(r'<script[^>]*>.*?</script>', '', body, flags=re.DOTALL)
        body = re.sub(r'<style[^>]*>.*?</style>', '', body, flags=re.DOTALL)
        body = re.sub(r'<[^>]+>', ' ', body)
        body = re.sub(r'\s+', ' ', body).strip()
        
        # 清理过长的内容
        if len(body) > 50000:
            body = body[:50000] + "...\n\n[内容过长，已截断]"
        
        return title, body
        
    except requests.exceptions.Timeout:
        return None, "请求超时"
    except requests.exceptions.ConnectionError:
        return None, "网络连接失败"
    except Exception as e:
        return None, f"错误: {str(e)[:50]}"


def save_article(title, body, url, output_dir, index=1):
    """保存文章到Markdown文件"""
    os.makedirs(output_dir, exist_ok=True)
    
    safe_title = re.sub(r'[\\/:*?"<>|]', '_', title)[:50]
    filename = f"{index:02d}_{safe_title}.md"
    filepath = os.path.join(output_dir, filename)
    
    content = f"""---
title: {title}
source: {url}
date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
---

# {title}

> 来源：{url}

{body}
"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"  💾 已保存: {filepath}")
    return filepath


# ============ 主流程 ============
def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        return
    
    query = sys.argv[1]
    count = MAX_RESULTS
    output_dir = DOWNLOAD_DIR
    no_download = False
    
    # 解析选项
    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == '--count' and i+1 < len(args):
            count = int(args[i+1])
            i += 2
        elif args[i] == '--output' and i+1 < len(args):
            output_dir = args[i+1]
            i += 2
        elif args[i] == '--no-download':
            no_download = True
            i += 1
        else:
            i += 1
    
    # 按日期建子目录
    today = datetime.now().strftime('%Y-%m-%d')
    output_dir = os.path.join(output_dir, today)
    
    print(f"\n🔍 搜索: \"{query}\"")
    print(f"📁 保存路径: {output_dir}")
    print(f"   {'仅搜索' if no_download else '搜索+下载'}")
    print("-" * 60)
    
    # Step 1: 搜索
    results = firecrawl_search(query, count)
    
    if not results:
        print("❌ 未找到结果")
        return
    
    print(f"\n✅ 找到 {len(results)} 条结果:\n")
    
    downloaded = 0
    skipped = 0
    failed = 0
    
    for idx, res in enumerate(results, 1):
        title = res.get('title', '无标题')
        url = res.get('url', '')
        desc = res.get('description', '')[:80]
        
        print(f"[{idx}] 📄 {title}")
        print(f"     URL: {url}")
        if desc:
            print(f"     简介: {desc}")
        
        if no_download:
            print()
            continue
        
        # 判断是否可下载
        if not is_downloadable(url):
            print(f"     ⏭️ 跳过: 不在白名单")
            skipped += 1
            print()
            continue
        
        print(f"     ↓ 下载中...")
        article_title, body = download_article(url)
        
        if body and len(body) > 200:
            filepath = save_article(article_title, body, url, output_dir, idx)
            downloaded += 1
            print(f"     字数: {len(body)}")
        else:
            print(f"     ❌ 下载失败: {body}")
            failed += 1
        
        print()
        time.sleep(1)  # 礼貌延迟
    
    # 汇总
    print("=" * 60)
    print(f"📊 汇总: 搜索{len(results)}条 | ✅下载{downloaded} | ⏭️跳过{skipped} | ❌失败{failed}")
    if downloaded > 0:
        print(f"📁 文件保存在: {os.path.abspath(output_dir)}")


if __name__ == "__main__":
    main()
