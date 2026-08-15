#!/usr/bin/env python3
"""
抖音/B站视频下载器 — 通过Edge CDP获取登录态cookie
用法: python douyin-download.py <抖音分享链接>
"""
import json, subprocess, time, websocket, os, sys, re

WIN_IP = open('/etc/resolv.conf').read().split('nameserver ')[1].split('\n')[0]
OUTPUT_DIR = "E:/课程/视频输出/下载素材"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_fresh_cookies(target_domain='douyin.com'):
    """从Edge CDP获取实时cookie"""
    try:
        tabs = json.loads(subprocess.run(
            ['curl','-s','--max-time','3',f'http://{WIN_IP}:19226/json'],
            capture_output=True,text=True,timeout=5).stdout)
        if not tabs:
            return None
        
        # 找一个普通标签页
        ws_url = tabs[0]['webSocketDebuggerUrl']
        for old in ['172.21.32.1','172.29.48.1','172.31.16.1']:
            ws_url = ws_url.replace(old, WIN_IP)
        
        ws = websocket.create_connection(ws_url, timeout=10)
        
        # 获取所有cookie
        ws.send(json.dumps({'id':1,'method':'Network.getAllCookies'}))
        time.sleep(2)
        resp = json.loads(ws.recv())
        cookies = resp.get('result',{}).get('cookies',[])
        
        # 只保留目标域名的cookie
        domain_cookies = [c for c in cookies if target_domain in c.get('domain','')]
        
        if domain_cookies:
            with open('/tmp/yt_cookies.txt','w') as f:
                f.write('# Netscape HTTP Cookie File\n')
                for c in domain_cookies:
                    domain = c.get('domain','').lstrip('.')
                    f.write(f'{domain}\tTRUE\t{c.get("path","/")}\t{"TRUE" if c.get("secure") else "FALSE"}\t{int(c.get("expires",0)) or 2147483647}\t{c.get("name","")}\t{c.get("value","")}\n')
            ws.close()
            return '/tmp/yt_cookies.txt'
        ws.close()
    except:
        pass
    return None

def download(url):
    print(f'📥 {url}')
    
    # 提取抖音短链接中的真实ID
    if 'v.douyin.com' in url:
        # 先解析短链接
        r = subprocess.run(['curl','-s','-L','--max-time','5','-o','/dev/null','-w','%{url_effective}', url],
            capture_output=True,text=True,timeout=10)
        real_url = r.stdout.strip()
        if real_url:
            print(f'  真实链接: {real_url[:60]}...')
            url = real_url
    
    # 获取cookie
    domain = 'douyin.com' if 'douyin' in url else 'bilibili.com' if 'bilibili' in url else ''
    if domain:
        cookie_file = get_fresh_cookies(domain)
        if cookie_file:
            print(f'  ✅ 获取到登录cookie')
    
    # 下载
    cmd = ['yt-dlp', '--no-check-certificate',
           '-o', f'{OUTPUT_DIR}/%(title)s_%(id)s.%(ext)s']
    if cookie_file:
        cmd += ['--cookies', cookie_file]
    cmd += ['--add-header', 'User-Agent:Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36']
    cmd += [url]
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    
    if r.returncode == 0:
        # 提取文件路径
        for line in r.stdout.split('\n'):
            if '.mp4' in line or '.flv' in line:
                print(f'✅ {line.strip()}')
                return line.strip()
        print('✅ 下载完成')
        return True
    else:
        err = r.stderr[-300:]
        if 'cookie' in err.lower():
            print(f'❌ 需要登录抖音后再试')
            print(f'   请在Edge中打开 https://www.douyin.com 登录')
        elif '412' in err:
            print(f'❌ B站反爬，需要手动下载')
        else:
            print(f'❌ {err[:200]}')
        return None

if __name__ == '__main__':
    url = sys.argv[1] if len(sys.argv) > 1 else input('粘贴分享链接: ')
    download(url)
