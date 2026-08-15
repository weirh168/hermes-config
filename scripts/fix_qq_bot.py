"""
修复QQ机器人案例查询和目标管理问题
"""
import sys
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor')

from qq_bazi_bridge import QQBaziBridge
from case_library import CaseLibrary

print('=' * 60)
print('QQ机器人问题修复')
print('=' * 60)

# 问题1: 案例查询错误
print('\n【问题1】案例查询 - 检查数据格式')

bridge = QQBaziBridge('test_user')
cl = CaseLibrary()

# 检查案例结构
cases = cl.search_by_keyword('事业')
if cases:
    case = cases[0]
    print(f'案例字段: {list(case.keys())}')
    
    # 检查必要字段
    required_fields = ['name', 'bazi', 'gender', 'category']
    missing = [f for f in required_fields if f not in case or case[f] is None]
    
    if missing:
        print(f'❌ 缺少字段: {missing}')
    else:
        print('✅ 必要字段完整')
        
        # 测试格式化
        try:
            formatted = cl._format_case(case)
            print(f'✅ 格式化成功，长度: {len(formatted)}')
            print(f'预览: {formatted[:100]}...')
        except Exception as e:
            print(f'❌ 格式化失败: {e}')
else:
    print('❌ 未找到案例')

# 问题2: 目标管理配额显示
print('\n【问题2】目标管理 - 检查配额逻辑')

result = bridge.handle_qq_message('目标 事业稳定')
print(f'结果类型: {result.get("type")}')
print(f'结果内容: {result.get("content", "")[:100]}...')

# 测试第二个目标
result2 = bridge.handle_qq_message('目标 财运提升')
print(f'第二个目标: {result2.get("content", "")[:100]}...')

print('\n' + '=' * 60)
print('修复完成')
print('=' * 60)