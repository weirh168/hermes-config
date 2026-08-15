"""
QQ机器人案例查询问题诊断脚本
"""
import sys
sys.path.insert(0, 'C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor')

from case_library import CaseLibrary
from qq_bazi_bridge import QQBaziBridge

print('=' * 60)
print('QQ机器人案例查询问题诊断')
print('=' * 60)

# 1. 检查案例库
print('\n【步骤1】检查案例库')
cl = CaseLibrary()
cases = cl.get_all_cases()
print(f'总案例数: {len(cases)}')

# 2. 检查字段完整性
print('\n【步骤2】检查字段完整性')
missing_name = 0
for i, case in enumerate(cases):
    if 'name' not in case or case.get('name') is None:
        missing_name += 1
        if missing_name <= 5:
            print(f'  案例{i}: 缺少name字段')

print(f'缺少name字段的案例: {missing_name}个')

# 3. 测试搜索
print('\n【步骤3】测试搜索')
search_cases = cl.search_by_keyword('事业')
print(f'找到 {len(search_cases)} 个事业案例')

# 4. 测试格式化
print('\n【步骤4】测试格式化')
for i, case in enumerate(search_cases[:10]):
    try:
        formatted = cl._format_case(case)
        print(f'  案例{i}: ✅ 成功')
    except Exception as e:
        print(f'  案例{i}: ❌ 失败 - {e}')

# 5. 测试桥接器
print('\n【步骤5】测试桥接器')
bridge = QQBaziBridge('test_user')
result = bridge.handle_qq_message('案例 事业')
print(f'结果类型: {result.get("type")}')
print(f'结果内容: {result.get("content", "")[:200]}...')

print('\n' + '=' * 60)
print('诊断完成')
print('=' * 60)