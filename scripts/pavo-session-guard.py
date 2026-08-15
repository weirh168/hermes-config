#!/usr/bin/env python3
"""Pavo 浏览器会话守护 — 自动恢复 + 进度续跑"""
import sys, json, time

PAVO_URL = "https://app.pavo-ai.work"
EMAIL = "228335689@qq.com"
PASSWORD = "Zxcvbnm@139579"

def log(msg):
    print(f"[GUARD] {msg}", flush=True)

def check_alive():
    """三连检查页面是否存活"""
    from hermes_tools import terminal, browser_navigate, browser_snapshot, browser_console, browser_scroll
    
    snapshot = browser_snapshot()
    if snapshot.get("snapshot") == "(empty page)" or snapshot.get("element_count", 1) == 0:
        url = browser_console("window.location.href")
        if url and url.get("result"):
            log(f"页面在 {url['result']} 但为空")
        else:
            log("页面完全空白")
        return False
    return True

def recover_session():
    """恢复 Pavo 会话"""
    from hermes_tools import browser_navigate, browser_snapshot, browser_console, browser_type, browser_click, browser_scroll
    import time
    
    log("恢复会话中...")
    browser_navigate(PAVO_URL)
    time.sleep(6)
    
    snap = browser_snapshot()
    has_signin = any("Sign In" in str(b) for b in [snap])
    
    # 检查是否已登录
    html = browser_console("document.body.innerHTML")
    if html and "Sign In" in str(html):
        log("需要重新登录")
        clicks = browser_console("Array.from(document.querySelectorAll('button')).filter(b => b.innerText.includes('Sign In')).map(b => b.innerHTML)")
        # 用 JS 点击 Sign In
        browser_console("document.querySelector('button')?.click()")  # 迂回策略
        
        # 填登录表单
        time.sleep(3)
        snap2 = browser_snapshot()
        # 找到 email/password 输入框
        browser_console("const inputs = document.querySelectorAll('input'); if(inputs[0]) { const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set; s.call(inputs[0],'{}'); inputs[0].dispatchEvent(new Event('input',{bubbles:true})) }".format(EMAIL))
        time.sleep(1)
        browser_console("const inputs = document.querySelectorAll('input'); if(inputs[1]) { const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set; s.call(inputs[1],'{}'); inputs[1].dispatchEvent(new Event('input',{bubbles:true})) }".format(PASSWORD))
        time.sleep(1)
        # 点 Sign In
        browser_console("const btns = Array.from(document.querySelectorAll('button')); const si = btns.find(b => b.innerText.includes('Sign In')); if(si) si.click()")
        time.sleep(5)
        log("登录完成")
    else:
        log("会话仍在，无需登录")
    
    return True

def open_latest_project():
    """打开最近的项目"""
    from hermes_tools import browser_click, browser_snapshot, browser_console
    import time
    
    # 点击 Project
    browser_console("const btns = Array.from(document.querySelectorAll('button')); const p = btns.find(b => b.innerText.includes('Project')); if(p) p.click()")
    time.sleep(3)
    
    # 获取项目列表
    log("查找最新项目")
    projects = browser_console("Array.from(document.querySelectorAll('button')).filter(b => b.innerText.trim().length > 0 && b.innerText.trim().length < 30 && !['Pavo Home','Inspiration','Project','Assets','Account','Settings','New Work','Hot','Explore','Fun Clips','Creative Images','Sci-Fi FX','Pets Magic','Dance','Ad Creatives','Sign In','Send','Top','plus','Stop'].includes(b.innerText.trim())).map(b => b.innerText.trim())")
    if projects and projects.get("result"):
        log(f"项目列表: {projects['result']}")
    
    # 点击第一个项目
    browser_console("const btns = Array.from(document.querySelectorAll('button')); const projects = btns.filter(b => b.innerText.trim().length > 0 && b.innerText.trim().length < 30 && !['Pavo Home','Inspiration','Project','Assets','Account','Settings','New Work','Hot','Explore','Fun Clips','Creative Images','Sci-Fi FX','Pets Magic','Dance','Ad Creatives','Sign In','Send','Top','plus','Stop'].includes(b.innerText.trim())); if(projects.length > 0) projects[0].click()")
    time.sleep(4)
    log("项目已打开")

def get_current_step():
    """读取当前进度"""
    from hermes_tools import browser_console
    text = browser_console("document.body.innerText")
    if text and text.get("result"):
        body = text["result"]
        for step in range(1, 9):
            if f"第 {step} 步" in body:
                if "Resolved" in body[body.index(f"第 {step} 步"):body.index(f"第 {step} 步")+200]:
                    log(f"Step {step}: Resolved ✅")
                elif "Generating" in body[body.index(f"第 {step} 步"):body.index(f"第 {step} 步")+200]:
                    log(f"Step {step}: Generating... 🔄")
                elif "Completed" in body[body.index(f"第 {step} 步"):body.index(f"第 {step} 步")+200]:
                    log(f"Step {step}: Completed ✅")
                else:
                    log(f"Step {step}: Active")
        return body
    return None

def find_and_click_continue():
    """查找并点击 Continue 按钮（多种策略）"""
    from hermes_tools import browser_console, browser_scroll
    import time
    
    # 策略1: 直接查找 DOM 中的 Continue 按钮
    result = browser_console("const btns = Array.from(document.querySelectorAll('button')); const c = btns.find(b => b.innerText.trim() === 'Continue'); if(c) { c.click(); 'clicked' } else { 'not found' }")
    if result and result.get("result") == "clicked":
        log("Continue 已点击 (策略1)")
        time.sleep(2)
        return True
    
    # 策略2: 展开所有 Completed 折叠区再找
    log("策略1失败，尝试展开折叠区")
    browser_console("Array.from(document.querySelectorAll('button')).filter(b => b.innerText.includes('Completed') && b.innerText.includes('steps')).forEach(b => b.click())")
    time.sleep(2)
    
    result2 = browser_console("const btns = Array.from(document.querySelectorAll('button')); const c = btns.find(b => b.innerText.trim() === 'Continue'); if(c) { c.click(); 'clicked' } else { 'not found' }")
    if result2 and result2.get("result") == "clicked":
        log("Continue 已点击 (策略2)")
        return True
    
    # 策略3: 滚动到底部
    browser_scroll("down")
    time.sleep(1)
    browser_scroll("down")
    time.sleep(1)
    
    result3 = browser_console("const btns = Array.from(document.querySelectorAll('button')); const c = btns.find(b => b.innerText.trim() === 'Continue'); if(c) { c.click(); 'clicked' } else { 'not found' }")
    if result3 and result3.get("result") == "clicked":
        log("Continue 已点击 (策略3)")
        return True
    
    log("⚠️ 找不到 Continue 按钮")
    return False

if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    
    if action == "status":
        result = get_current_step()
        print(json.dumps({"status": "ok" if result else "empty"}))
    elif action == "recover":
        ok = recover_session()
        print(json.dumps({"recovered": ok}))
    elif action == "continue":
        ok = find_and_click_continue()
        print(json.dumps({"clicked": ok}))
    elif action == "open_project":
        open_latest_project()
        print(json.dumps({"opened": True}))
