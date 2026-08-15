#!/usr/bin/env python3
"""统一视觉API — Kimi优先，余额不足自动切通义千问VL"""
import requests, base64, json, os, time

KIMI_KEY = ""
DS_KEY = ""
KIMI_BALANCE_OK = True  # 假设Kimi余额充足
CHECK_INTERVAL = 3600   # 每小时检查一次Kimi余额
LAST_CHECK = 0

MODEL_CONFIGS = {
    "kimi": {
        "url": "https://api.moonshot.cn/v1/chat/completions",
        "model": "moonshot-v1-8k-vision-preview",
        "max_tokens": 500,
    },
    "qwen": {
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "model": "qwen-vl-plus",
        "max_tokens": 500,
    },
}

def _load_keys():
    global KIMI_KEY, DS_KEY
    if not KIMI_KEY:
        with open("C:/Users/P15/AppData/Local/hermes/kimi.env") as f:
            for line in f:
                if "KIMI_CN_API_KEY" in line and "=" in line:
                    KIMI_KEY = line.split("=",1)[1].strip().strip(chr(34)).strip(chr(39))
                    break
    if not DS_KEY:
        with open("C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env") as f:
            for line in f:
                if "DASHSCOPE_API_KEY" in line and "=" in line:
                    DS_KEY = line.split("=",1)[1].strip().strip(chr(34)).strip(chr(39))
                    break

def _check_kimi_balance():
    """检查Kimi余额，余额不足时标记切换"""
    global KIMI_BALANCE_OK, LAST_CHECK
    if time.time() - LAST_CHECK < CHECK_INTERVAL:
        return KIMI_BALANCE_OK
    
    _load_keys()
    r = requests.post("https://api.moonshot.cn/v1/chat/completions",
        headers={"Authorization": f"Bearer {KIMI_KEY}"},
        json={"model":"kimi-k2.6","messages":[{"role":"user","content":"ok"}],"max_tokens":3,"temperature":1},
        timeout=10)
    
    if r.status_code == 429:
        err_msg = r.json().get("error",{}).get("message","")
        if "insufficient balance" in err_msg or "suspended" in err_msg:
            print("[vision] ⚠️ Kimi余额不足，切换到通义千问VL")
            KIMI_BALANCE_OK = False
        else:
            KIMI_BALANCE_OK = True  # 429可能是限流，不是欠费
    elif r.status_code == 200:
        KIMI_BALANCE_OK = True
    
    LAST_CHECK = time.time()
    return KIMI_BALANCE_OK

def vision_api(image_path, prompt="描述这张图", max_tokens=200):
    """统一视觉API：Kimi优先 → 余额不足自动切通义千问VL"""
    _load_keys()
    
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    
    # 尝试Kimi
    if _check_kimi_balance():
        cfg = MODEL_CONFIGS["kimi"]
        r = requests.post(cfg["url"],
            headers={"Authorization": f"Bearer {KIMI_KEY}"},
            json={"model": cfg["model"], "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                {"type": "text", "text": prompt}
            ]}], "max_tokens": max_tokens},
            timeout=30)
        
        if r.status_code == 200:
            return {"provider": "kimi", "result": r.json()["choices"][0]["message"]["content"]}
        elif r.status_code == 429:
            err = r.json().get("error",{}).get("message","")
            if "insufficient balance" in err or "suspended" in err:
                print("[vision] Kimi余额不足，切换到通义千问VL")
                KIMI_BALANCE_OK = False
    
    # 降级到通义千问VL(推荐qwen3-vl-plus, 1.4s实测)
    print("[vision] 使用通义千问VL")
    cfg = MODEL_CONFIGS["qwen"]
    r = requests.post(cfg["url"],
        headers={"Authorization": f"Bearer {DS_KEY}"},
        json={"model": cfg["model"], "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
            {"type": "text", "text": prompt}
        ]}], "max_tokens": max_tokens},
        timeout=30)
    
    if r.status_code == 200:
        return {"provider": "qwen", "result": r.json()["choices"][0]["message"]["content"]}
    else:
        return {"provider": "error", "result": f"视觉API全部不可用: HTTP {r.status_code}"}

if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 2:
        img_path = sys.argv[1]
        prompt = sys.argv[2] if len(sys.argv) >= 3 else "请详细描述这张图片的内容，包含所有可见文字、物体、场景。"
        max_tok = int(sys.argv[3]) if len(sys.argv) >= 4 else 800
        if not os.path.exists(img_path):
            print(f"错误: 图片不存在: {img_path}")
            sys.exit(1)
        result = vision_api(img_path, prompt, max_tokens=max_tok)
        print(f"使用: {result['provider']}")
        print(f"结果: {result['result']}")
    else:
        # 无参数时跑快速测试
        test_img = "F:/风水/采集图片/ai_generated/bedroom_开头.png"
        if os.path.exists(test_img):
            result = vision_api(test_img, "用5字描述")
            print(f"使用: {result['provider']}")
            print(f"结果: {result['result']}")
        else:
            print("用法: python vision_unified.py <图片路径> [提示词] [max_tokens]")
