#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
collect_guwen.py — 国学/命理古籍采集（维基文库API，合法公开资源）
采集核心命理古籍全文 → 存入知识库

用法: python collect_guwen.py [书名1 书名2 ...]
      python collect_guwen.py            # 默认采集核心清单
      python collect_guwen.py --list     # 列出清单
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT_DIR = Path(r"E:/课程/福运堂知识库/00_古籍库")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0"
API = "https://zh.wikisource.org/w/api.php"

# 核心命理古籍清单（书名 → 说明）
GUWEN_LIST = {
    "滴天髓": "命理核心·日主强弱格局",
    "三命通会": "命理经典·十二卷全",
    "渊海子平": "命理鼻祖·子平法",
    "穷通宝鉴": "调候用神",
    "子平真诠": "格局法经典",
    "神峰通考": "病药说",
    "增删卜易": "六爻占卜经典",
    "卜筮正宗": "六爻占卜",
    "梅花易数": "象数占卜",
    "周易": "群经之首",
    "葬书": "风水经典",
    "撼龙经": "风水·形势",
    "疑龙经": "风水·形势",
    "青囊奥语": "风水·理气",
    "天玉经": "风水·理气",
    "五行大义": "五行理论",
    "太乙神数": "三式之一",
    "奇门遁甲": "三式之一",
    "大六壬": "三式之一",
    "珞琭子三命消息赋": "命理赋文",
    "五行精纪": "命理·宋",
    "渊海子平评注": "命理注释",
    "三命通会笺注": "命理注释",
    "命理约言": "命理",
    "星平会海": "命理",
    "月谈赋": "命理赋文",
    "金锁赋": "命理赋文",
    "继善篇": "命理赋文",
    "千里命稿": "现代命理",
    "人鉴": "相学",
    "麻衣相法": "相学",
    "柳庄相法": "相学",
    "阳宅三要": "阳宅风水",
    "八宅明镜": "阳宅风水",
    "地理五诀": "阴宅风水",
    "沈氏玄空学": "玄空风水",
    "撼龙经注": "风水注释",
}


def api_call(params, retries=4):
    """调用维基文库API（用curl，Python urllib SSL握手不稳）"""
    params = {**params, 'format': 'json'}
    url = API + '?' + urllib.parse.urlencode(params)
    import subprocess
    for i in range(retries):
        try:
            r = subprocess.run(
                ['curl', '-s', '--max-time', '25', '-H', f'User-Agent: {UA}', url],
                capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=30)
            if r.returncode == 0 and r.stdout.strip().startswith('{'):
                return json.loads(r.stdout)
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(1.5)
        time.sleep(1.5)
    return None


def search_page(title):
    """搜索维基文库中的页面"""
    data = api_call({
        'action': 'query', 'list': 'search',
        'srsearch': title, 'srlimit': 5, 'srnamespace': 0,
    })
    if not data:
        return None
    for r in data.get('query', {}).get('search', []):
        t = r['title']
        # 精确匹配优先
        if t == title:
            return t
    # 模糊：取第一个
    for r in data.get('query', {}).get('search', []):
        if title in r['title'] or r['title'] in title:
            return r['title']
    return None


def get_wikitext(page):
    """获取页面wikitext全文（含子页面递归）"""
    import re
    # 主页面
    data = api_call({
        'action': 'parse', 'page': page, 'prop': 'wikitext',
        'formatversion': 2,
    })
    if not data or 'parse' not in data:
        return None
    wt = data['parse'].get('wikitext', '')

    # 检测子页面链接 [[滴天髓/01|通天論]] 或 [[/卷一|卷一]] 相对路径
    sub_pages = set()
    for m in re.finditer(r'\[\[([^\]|]+)(?:\|[^\]]*)?\]\]', wt):
        sub = m.group(1).strip()
        if sub.startswith('/'):
            # 相对路径 → 补全
            sub_pages.add(page.rstrip('/') + sub)
        elif '/' in sub and sub.startswith(page.split('/')[0]):
            sub_pages.add(sub)
    if not sub_pages:
        return wt

    # 递归获取子页面
    full = wt
    for sp in sorted(sub_pages, key=lambda x: len(x)):
        sub_data = api_call({
            'action': 'parse', 'page': sp, 'prop': 'wikitext',
            'formatversion': 2,
        })
        if sub_data and 'parse' in sub_data:
            sub_wt = sub_data['parse'].get('wikitext', '')
            # 替换链接标记为子页面内容（两种格式+相对路径）
            rel = '/' + sp.rsplit('/', 1)[-1]
            full = full.replace(f'[[{rel}|', f'[[{sp}|').replace(f'[[{rel}]]', f'[[{sp}]]')
            full = re.sub(rf'\[\[{re.escape(sp)}(\|[^\]]*)?\]\]', sub_wt, full)
        time.sleep(0.8)
    return full


def clean_wikitext(wt):
    """清理wikitext为纯文本"""
    # 移除模板 {{...}}
    while '{{' in wt:
        start = wt.find('{{')
        depth = 1
        i = start + 2
        while i < len(wt) and depth > 0:
            if wt[i:i+2] == '{{':
                depth += 1
                i += 2
            elif wt[i:i+2] == '}}':
                depth -= 1
                i += 2
            else:
                i += 1
        wt = wt[:start] + wt[i:]
    # 移除文件/链接标记
    wt = re.sub(r'\[\[File:[^\]]*\]\]', '', wt)
    wt = re.sub(r'\[\[文件:[^\]]*\]\]', '', wt)
    # 链接 [[a|b]] → b, [[a]] → a
    wt = re.sub(r'\[\[([^|\]]*)\|([^\]]*)\]\]', r'\2', wt)
    wt = re.sub(r'\[\[([^\]]*)\]\]', r'\1', wt)
    # 移除ref
    wt = re.sub(r'<ref[^>]*>.*?</ref>', '', wt, flags=re.S)
    wt = re.sub(r'<ref[^>]*/>', '', wt)
    # 移除HTML标签
    wt = re.sub(r'<[^>]+>', '', wt)
    # 合并空行
    wt = re.sub(r'\n{3,}', '\n\n', wt)
    return wt.strip()


def collect(title, desc):
    """采集一本书"""
    print(f"  🔍 搜索《{title}》...")
    try:
        page = search_page(title)
        if not page:
            print(f"    ⚠️ 未找到，跳过")
            return False
        print(f"    📄 找到: {page}")
        wt = get_wikitext(page)
        if not wt:
            print(f"    ⚠️ 无内容")
            return False
        text = clean_wikitext(wt)
        if len(text) < 50:
            print(f"    ⚠️ 内容过短({len(text)}字)")
            return False
        # 保存
        safe = re.sub(r'[\\/:*?"<>|]', '_', title)
        out = OUT_DIR / f"{safe}.md"
        out.write_text(
            f"# {title}\n\n> 来源: 维基文库 (zh.wikisource.org) | {desc}\n> 采集时间: 2026-08-10\n\n{text}",
            encoding='utf-8'
        )
        print(f"    ✅ 保存 {len(text)}字 → {out.name}")
        return True
    except Exception as e:
        print(f"    ❌ 错误: {e}")
        return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if '--list' in sys.argv:
        for k, v in GUWEN_LIST.items():
            print(f"  {k}: {v}")
        return
    if len(sys.argv) > 1 and not sys.argv[1].startswith('--'):
        targets = sys.argv[1:]
        items = [(t, GUWEN_LIST.get(t, '自定义')) for t in targets]
    else:
        items = list(GUWEN_LIST.items())

    print(f"📚 古籍采集启动（维基文库）: {len(items)}本")
    print(f"📁 输出: {OUT_DIR}")
    ok = fail = 0
    for title, desc in items:
        if collect(title, desc):
            ok += 1
        else:
            fail += 1
        time.sleep(1)  # 礼貌限速
    print(f"\n📊 完成: ✅{ok} ❌{fail} 共{len(items)}")


if __name__ == '__main__':
    main()
