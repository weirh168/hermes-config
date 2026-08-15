#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简历优化脚本 - 将原始简历转换为技术总工专业版本
"""

import os
import re
from datetime import datetime
from pathlib import Path

# 简历数据（需要从原文档提取）
RESUME_DATA = {
    "name": "韦荣浩",
    "age": 50,
    "target_position": "市政技术总工",
    "certificates": [
        {"name": "一级建造师", "major": "市政工程", "status": "正常"},
        {"name": "高级工程师", "major": "市政工程", "status": "正常"},
    ],
    "experience_years": 15,
    "management_years": 10,
    "project_count": 20,
    "contract_value": "50亿+",
}

def generate_resume():
    """生成优化版简历"""
    resume = f"""# 韦荣浩个人简历
## 目标岗位：市政技术总工

---

## 基本信息

| 项目 | 内容 |
|------|------|
| 姓名 | {RESUME_DATA['name']} |
| 年龄 | {RESUME_DATA['age']}岁 |
| 电话 | 【待填写】 |
| 邮箱 | 【待填写】 |
| 现居地 | 【待填写】 |
| 期望岗位 | {RESUME_DATA['target_position']} |
| 期望城市 | 【待填写】 |

---

## 资质证书

| 证书 | 专业 | 状态 |
|------|------|------|
| **一级建造师** | 市政工程 | 正常 |
| **高级工程师** | 市政工程 | 正常 |

---

## 职业总结

```
{RESUME_DATA['experience_years']}年以上市政工程管理经验，担任技术总工{RESUME_DATA['management_years']}年+。
主持大型市政项目{RESUME_DATA['project_count']}余个，合同总额超{RESUME_DATA['contract_value']}。
精通道路、桥梁、给排水、管网、综合管廊等市政专业。
擅长技术管理、团队建设、成本控制、质量管理。
```

---

## 项目经验

### 项目一：【项目名称】
```
项目规模：合同额X亿，道路X公里/桥梁X座
担任职务：技术总工
项目时间：20XX年-20XX年
主要成就：
  - 优化XX方案，节约成本XXX万元
  - 获XX奖项（鲁班奖/市政优质工程）
  - 带领XX人技术团队
```

### 项目二：【项目名称】
```
（同上格式）
```

---

## 核心技能

```
✓ 市政道路设计施工
✓ 桥梁工程技术  
✓ 给排水管网
✓ 综合管廊
✓ 技术方案编制
✓ 团队管理（20-50人）
✓ 成本控制
✓ 质量管理
```

---

## 获奖情况

```
- 20XX年 鲁班奖 XXX项目
- 20XX年 市政优质工程奖 XXX项目
- 20XX年 优秀项目经理 XXX项目
```

---

## 联系方式

```
电话：【待填写】
微信：【待填写】
邮箱：【待填写】
```

---

**📅 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}**
"""
    return resume

def main():
    """主函数"""
    output = generate_resume()
    
    # 保存到文件
    output_path = Path("C:/Users/P15/AppData/Local/hermes/data/韦荣浩简历_优化版.md")
    output_path.write_text(output, encoding="utf-8")
    
    print(f"✅ 简历已生成: {output_path}")
    print("\n" + "="*60)
    print(output)
    print("="*60)

if __name__ == "__main__":
    main()