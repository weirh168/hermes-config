"""
OmniRoute 稳定性监控脚本
- 检查端口20128是否监听
- 检查API连通性
- 测试实际调用
- 输出状态JSON供cron使用
"""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

OMNIROUTE_URL = "http://localhost:20128/v1"
CHECK_INTERVAL = 30

def check_port():
    """检查端口监听（socket方式，兼容Windows）"""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        result = s.connect_ex(('127.0.0.1', 20128))
        s.close()
        return result == 0
    except Exception:
        return False

def check_api():
    """检查API连通性"""
    try:
        import urllib.request
        # 禁用代理（本地服务）
        proxy_handler = urllib.request.ProxyHandler({})
        opener = urllib.request.build_opener(proxy_handler)
        req = urllib.request.Request(f"{OMNIROUTE_URL}/models", method='GET')
        with opener.open(req, timeout=5) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode('utf-8'))
                return True, len(data.get('data', []))
    except Exception as e:
        return False, str(e)
    return False, 'unknown'

def check_chat():
    """测试实际调用（curl方式，用已验证可用的稳定模型）"""
    import subprocess
    try:
        cmd = [
            'curl', '-s', '--connect-timeout', '5', '--max-time', '20',
            '-X', 'POST', f"{OMNIROUTE_URL}/chat/completions",
            '-H', 'Content-Type: application/json',
            '-d', json.dumps({
                "model": "oc/deepseek-v4-flash-free",
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 5,
                "stream": False
            })
        ]
        start = time.time()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        latency = round((time.time() - start) * 1000)
        if result.returncode == 0 and 'choices' in result.stdout:
            return True, latency
        return False, result.stdout[:100] or result.stderr[:100]
    except Exception as e:
        return False, str(e)

def main():
    port_ok = check_port()
    api_ok, model_count = check_api()
    chat_ok, latency = check_chat()

    status = {
        'timestamp': datetime.now().isoformat(),
        'port_listening': port_ok,
        'api_ok': api_ok,
        'model_count': model_count if isinstance(model_count, int) else 0,
        'chat_ok': chat_ok,
        'latency_ms': latency if isinstance(latency, (int, float)) else None,
        'healthy': port_ok and api_ok and chat_ok
    }

    # 保存状态
    out_path = Path.home() / '.hermes' / 'cache' / 'omniroute_health.json'
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

    # 输出人类可读状态
    emoji = '✅' if status['healthy'] else '❌'
    print(f"{emoji} OmniRoute 健康检查: {'正常' if status['healthy'] else '异常'}")
    print(f"  端口: {'✅ 监听' if port_ok else '❌ 未监听'}")
    print(f"  API: {'✅ ' + str(model_count) + '个模型' if api_ok else '❌ 不可达'}")
    print(f"  调用: {'✅ ' + str(latency) + 'ms' if chat_ok else '❌ 失败'}")

    return 0 if status['healthy'] else 1

if __name__ == '__main__':
    sys.exit(main())
