"""
指挥官健康监控系统
定期检查Profile健康状态，自动恢复异常
"""

import subprocess
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List

# 健康状态文件
HEALTH_FILE = Path.home() / '.hermes/cache/commander_health.json'

# Profile列表
PROFILES = [
    'default',
    'weixin-bazi',
    'marketing',
    'coding',
    'fengshui',
    'finance',
    'legal',
    'hr',
    'strategy',
    'operations',
    'sauerkraut',
    'mingli',
]


def check_gateway_status(profile: str) -> Dict[str, Any]:
    """检查Gateway状态"""
    try:
        result = subprocess.run(
            ['hermes', 'gateway', 'status', '-p', profile],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        is_running = 'running' in result.stdout.lower() or result.returncode == 0
        
        return {
            'profile': profile,
            'gateway_running': is_running,
            'last_check': datetime.now().isoformat(),
            'status': 'healthy' if is_running else 'unhealthy'
        }
    except Exception as e:
        return {
            'profile': profile,
            'gateway_running': False,
            'last_check': datetime.now().isoformat(),
            'status': 'error',
            'error': str(e)
        }


def check_profile_memory(profile: str) -> Dict[str, Any]:
    """检查Profile内存占用"""
    try:
        result = subprocess.run(
            ['hermes', 'profile', 'status', profile],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        # 尝试提取内存信息
        memory_mb = 0
        for line in result.stdout.split('\n'):
            if 'memory' in line.lower() or '内存' in line:
                try:
                    memory_mb = int(''.join(filter(str.isdigit, line)) or 0)
                except:
                    pass
        
        return {
            'profile': profile,
            'memory_mb': memory_mb,
            'last_check': datetime.now().isoformat()
        }
    except:
        return {
            'profile': profile,
            'memory_mb': 0,
            'last_check': datetime.now().isoformat()
        }


def restart_gateway(profile: str) -> bool:
    """重启Gateway"""
    try:
        subprocess.run(
            ['hermes', '-p', profile, 'gateway', 'restart'],
            capture_output=True,
            timeout=30
        )
        return True
    except:
        return False


def auto_recovery(profile: str) -> Dict[str, Any]:
    """自动恢复异常Profile"""
    status = check_gateway_status(profile)
    
    if status['status'] == 'healthy':
        return {'profile': profile, 'action': 'none', 'result': 'already_healthy'}
    
    # 尝试重启
    print(f"尝试重启 {profile} Gateway...")
    success = restart_gateway(profile)
    
    if success:
        # 等待启动
        import time
        time.sleep(3)
        
        # 验证
        new_status = check_gateway_status(profile)
        if new_status['status'] == 'healthy':
            return {'profile': profile, 'action': 'restart', 'result': 'success'}
        else:
            return {'profile': profile, 'action': 'restart', 'result': 'failed'}
    else:
        return {'profile': profile, 'action': 'restart', 'result': 'error'}


def run_health_check() -> Dict[str, Any]:
    """执行全面健康检查"""
    results = {
        'timestamp': datetime.now().isoformat(),
        'profiles': {}
    }
    
    for profile in PROFILES:
        gw_status = check_gateway_status(profile)
        mem_status = check_profile_memory(profile)
        
        results['profiles'][profile] = {
            **gw_status,
            **mem_status
        }
        
        # 自动恢复
        if gw_status['status'] == 'unhealthy':
            recovery = auto_recovery(profile)
            results['profiles'][profile]['recovery'] = recovery
    
    # 保存结果
    HEALTH_FILE.parent.mkdir(parents=True, exist_ok=True)
    HEALTH_FILE.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    
    return results


def get_health_summary() -> str:
    """获取健康状态摘要"""
    if not HEALTH_FILE.exists():
        return "无健康检查记录"
    
    try:
        data = json.loads(HEALTH_FILE.read_text(encoding='utf-8'))
    except:
        return "无法读取健康检查记录"
    
    healthy_count = sum(
        1 for p in data.get('profiles', {}).values()
        if p.get('status') == 'healthy'
    )
    total = len(data.get('profiles', {}))
    
    return f"健康状态: {healthy_count}/{total} 正常"


if __name__ == '__main__':
    print("健康监控系统测试")
    print("=" * 50)
    
    results = run_health_check()
    print(get_health_summary())
    
    print("\n详细状态:")
    for profile, status in results['profiles'].items():
        gw = "✅" if status.get('gateway_running') else "❌"
        print(f"  {gw} {profile}: {status.get('status', 'unknown')}")
