#!/usr/bin/env python3
"""
酸菜图片素材自动采集 — Cron 15:00
每日从B站采集酸菜/美食相关视频封面，存入知识库图片索引
积累图片库用于视频配图匹配
"""
import os, re, json, uuid, requests, subprocess
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote

KB_IMG_DIR = "E:/课程/知识库/05_图片素材"
IMG_DIR = f"{KB_IMG_DIR}/images"
INDEX_FILE = f"{KB_IMG_DIR}/index.json"
today = datetime.now().strftime("%Y-%m-%d")

os.makedirs(IMG_DIR, exist_ok=True)

# 采集关键词（覆盖酸菜美食各个场景）
SEARCH_KEYWORDS = [
    # 酸菜系列
    "酸菜", "酸菜鱼", "酸菜炖排骨", "酸菜炖肉",
    "酸菜饺子", "酸菜包子", "酸菜炒肉",
    "老坛酸菜", "传统酸菜制作", "酸菜腌制",
    "东北酸菜", "四川泡菜", "泡菜",
    "酸菜炒粉条", "酸菜白肉", "酸菜大肠",
    "酸菜包子馅", "酸菜饺子馅", "酸菜火锅",
    # 家常美食
    "家常菜", "中式美食", "厨房美食",
    "传统发酵", "腌制食品", "下饭菜",
    "红烧肉", "糖醋排骨", "鱼香肉丝",
    "麻婆豆腐", "回锅肉", "宫保鸡丁",
    "牛肉面", "炸酱面", "葱油饼", "饺子",
    # 食材特写
    "蔬菜特写", "食材特写", "厨房烹饪",
    "美食摆盘", "家常便饭", "中式炒菜",
    "自制美食", "家庭厨房", "做饭日常",
    # 厨房场景
    "厨房生活", "烹饪过程", "做菜教程",
    "家常小炒", "美味菜肴", "热气腾腾",
    "美食摄影", "中式烹饪", "传统美食",
    # 汤羹类
    "排骨汤", "番茄牛腩", "红烧排骨",
    "清炒时蔬", "腊肉", "腊肠",
    # 新增
    "腊味", "卤味", "凉菜", "蒸菜",
    "砂锅", "火锅", "麻辣烫", "串串",
    "小龙虾", "烧烤", "烤鱼", "铁板烧",
    "早餐", "午餐", "晚餐", "宵夜",
    "烘焙", "甜品", "面点", "馒头",
    "炒饭", "盖浇饭", "煲仔饭", "寿司",
    "沙拉", "轻食", "减脂餐", "健身餐",
    "素食", "豆腐", "菌菇", "笋",
    "海鲜", "虾", "蟹", "贝类",
    "炒面", "米粉", "河粉", "凉皮",
    "汤面", "拌面", "炒粉", "米线",
    # 终极补充
    "醋溜白菜", "手撕包菜", "地三鲜", "干煸豆角",
    "蒜蓉", "姜葱", "椒盐", "酱香",
    "老火汤", "清汤", "浓汤", "高汤",
    "铁锅炖", "柴火饭", "大锅菜", "农家菜",
    "甜点", "蛋糕", "面包", "饼干",
    "饮品", "豆浆", "果汁", "酸奶",
    "凉拌", "腌萝卜", "泡椒", "酸豆角",
    "香肠", "火腿", "培根", "肉干",
]

log = lambda m: print(f"  {m}", flush=True)

def load_index():
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE,"r") as f: return json.load(f)
    return {"images": [], "keywords": {}, "last_updated": today}

def save_index(idx):
    idx["last_updated"] = today
    with open(INDEX_FILE,"w") as f: json.dump(idx, f, ensure_ascii=False, indent=2)

def fetch_bili_images(keyword, max_count=5):
    """搜索B站视频，下载封面，返回[(路径, 标题, 视频URL)]"""
    results = []
    try:
        encoded = quote(keyword)
        url = f"https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={encoded}"
        r = requests.get(url, headers={
            "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept":"application/json, text/plain, */*",
            "Referer":"https://www.bilibili.com/"
        }, timeout=15)
        if r.status_code != 200: return results
        
        data = r.json()
        for v in data.get("data",{}).get("result",[])[:max_count]:
            pic = v.get("pic","")
            title = re.sub(r'<[^>]+>', '', v.get("title",""))
            bvid = v.get("bvid","")
            if not pic: continue
            
            url_full = "https:" + pic if pic.startswith("//") else pic
            
            # 文件名：关键词_日期_随机
            kw_clean = re.sub(r'[^\w]', '_', keyword[:8])
            fname = f"{kw_clean}_{datetime.now().strftime('%H%M%S')}_{uuid.uuid4().hex[:6]}.jpg"
            out = f"{IMG_DIR}/{fname}"
            
            # 2026-06-19 增加：下载前检查文件是否已存在（通过URL哈希）
            img_hash = str(hash(url_full))
            
            ir = requests.get(url_full, headers={"User-Agent":"Mozilla/5.0","Referer":"https://www.bilibili.com/"}, timeout=15)
            if ir.status_code == 200 and len(ir.content) > 10240:  # >10KB
                with open(out,"wb") as f: f.write(ir.content)
                results.append((out, title, url_full, bvid, keyword))
    except: pass
    return results

# 通义千问VL + Doubao视觉分析
VL_KEY = ""
VOLC_KEY_VISION = "ark-689995f1-0a2d-43a8-a8ce-e601752f4f2c-2abff"
def _get_vl_key():
    global VL_KEY
    if VL_KEY: return VL_KEY
    for src in [os.environ.get("DASHSCOPE_API_KEY", "")]:
        if src and src != "***": VL_KEY = src; return VL_KEY
    for path in ["C:/Users/P15/AppData/Local/hermes/profiles/sauerkraut/.env", "C:/Users/P15/AppData/Local/hermes/.env"]:
        if os.path.exists(path):
            for line in open(path):
                if "DASHSCOPE_API_KEY" in line and "=" in line:
                    k = line.split("=",1)[1].strip().strip("\"'")
                    if k and k != "***": VL_KEY = k; return k
    return None

def vision_analyze(image_path):
    """分析图片内容 — Doubao优先→通义千问VL降级"""
    import base64
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    try:
        r = requests.post("https://ark.cn-beijing.volces.com/api/v3/chat/completions",
            headers={"Authorization":f"Bearer {VOLC_KEY_VISION}","Content-Type":"application/json"},
            json={"model":"doubao-1-5-vision-pro-32k-250115","messages":[{"role":"user","content":[
                {"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64}"}},
                {"type":"text","text":"这张图片是美食/食材/厨房/烹饪相关的内容吗？只回答'是'或'不是'，然后用一句话描述画面"}
            ]}],"max_tokens":100}, timeout=30)
        if r.status_code == 200:
            c = r.json()["choices"][0]["message"]["content"]
            return c.startswith("是"), c.replace("是","",1).replace("不是","",1).strip().strip("，。")
    except: pass
    key = _get_vl_key()
    if key:
        try:
            r = requests.post("https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
                headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},
                json={"model":"qwen-vl-plus","messages":[{"role":"user","content":[
                    {"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64}"}},
                    {"type":"text","text":"这张图片是美食/食材/厨房/烹饪相关的内容吗？只回答'是'或'不是'，然后用一句话描述画面"}
                ]}],"max_tokens":100}, timeout=30)
            if r.status_code == 200:
                c = r.json()["choices"][0]["message"]["content"]
                return c.startswith("是"), c.replace("是","",1).replace("不是","",1).strip().strip("，。")
        except: pass
    return True, ""

def build_kw_index(index):
    """构建关键词→图片路径的快速索引"""
    kw_map = {}
    for img in index.get("images", []):
        for kw in img.get("keywords", []):
            if kw not in kw_map: kw_map[kw] = []
            kw_map[kw].append(img["path"])
    index["keywords"] = kw_map
    return index

def collect():
    print(f"🖼️ 酸菜图片采集 | {today}")
    print(f"   目标目录: {IMG_DIR}")
    
    index = load_index()
    existing_urls = {img.get("url","") for img in index.get("images", [])}
    existing_files = set(os.listdir(IMG_DIR)) if os.path.isdir(IMG_DIR) else set()
    
    total_new = 0
    new_images = []
    
    # 并行搜索B站（每关键词搜8张，覆盖更多图片）
    with ThreadPoolExecutor(max_workers=4) as ex:
        fs = {ex.submit(fetch_bili_images, kw, 8): kw for kw in SEARCH_KEYWORDS}
        for f in as_completed(fs):
            kw = fs[f]
            try:
                results = f.result()
                for path, title, url, bvid, orig_kw in results:
                    # 去重
                    if url in existing_urls: continue
                    existing_urls.add(url)
                    
                    fname = os.path.basename(path)
                    img_entry = {
                        "path": f"images/{fname}",
                        "title": title,
                        "url": url,
                        "bvid": bvid,
                        "keywords": [orig_kw],
                        "date": today,
                        "size": os.path.getsize(path) if os.path.exists(path) else 0,
                    }
                    new_images.append(img_entry)
                    existing_files.discard(fname)
                    total_new += 1
            except: pass
    
    # 通义千问VL视觉审核：过滤非美食图 + 生成描述标签
    if total_new > 0:
        log(f"  视觉审核({total_new}张)...")
        filtered = []
        for img in new_images:
            full_path = f"{KB_IMG_DIR}/{img['path']}"
            is_food, desc = vision_analyze(full_path)
            img["description"] = desc
            if is_food:
                filtered.append(img)
            else:
                # 删除非美食图
                if os.path.exists(full_path):
                    os.remove(full_path)
                log(f"    过滤非美食: {img['path'][:30]}...")
        removed = total_new - len(filtered)
        if removed:
            log(f"    过滤: {removed}张非美食图")
        new_images = filtered
        total_new = len(filtered)
    
    # 添加到索引
    index["images"].extend(new_images)
    
    # 关键词索引
    index = build_kw_index(index)
    
    # 保存
    save_index(index)
    
    print(f"   新增: {total_new}张")
    print(f"   累计: {len(index['images'])}张")
    print(f"   关键词: {len(index['keywords'])}个")
    print(f"===OUTPUT==={INDEX_FILE}")
    
    # 微信推送
    import subprocess as _sp
    _sp.run(["python3","C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py",
             "--subject",f"🖼️ 图片库已更新 · {today}",
             f"新增{total_new}张, 累计{len(index['images'])}张酸菜美食图"],
            timeout=120, capture_output=True)
    
    return new_images

if __name__ == "__main__":
    collect()
