---
name: ziwei-doushu
category: mingli
description: 紫微斗数排盘引擎 — 基于倪海夏《天纪》体系，含完整排盘算法、四化系统、格局知识库（1100+行）、古籍原文。触发：紫微斗数排盘、命盘分析、格局判断、合盘分析。
trigger:
  - 紫微斗数
  - 紫微排盘
  - 命盘分析
  - 格局判断
  - 合盘
  - 倪海夏天纪
pinned: false
version: 1.0
author: Renhuai123 + 破局有道整合
license: MIT
related_skills: [mingli-enhanced-prediction, mianxiang-analyzer, bazi-analysis-format]
---

# 紫微斗数排盘引擎 v1.0

> 基于倪海夏《天纪》体系的紫微斗数开源排盘引擎
> 整合至破局有道智慧系统，与命理智能体协同工作

## 项目来源

- **原仓库**: https://github.com/Renhuai123/ziwei-doushu
- **在线体验**: https://metisziwei.com
- **作者**: 王多鱼AI
- **许可**: MIT（可自由商用，需保留署名）

## 核心能力

### 1. 排盘算法 (`lib/ziwei/algorithm.ts`)

```typescript
// 完整排盘流程
export function generateChart(birthInfo: BirthInfo): ZiweiChart
```

支持：
- 安命宫、定五行局
- 安十四主星
- 安辅星、杂耀
- 排大限流年
- 真太阳时校正

### 2. 格局知识库 (`lib/ziwei/patterns.ts`, 1118行)

已收录经典格局判定规则：
- 君臣庆会格
- 紫府同宫格
- 府相朝垣格
- 阳梁昌禄格
- 七杀朝斗格
- 日月并明格
- ... 等数十种格局

每个格局包含：
- 必须条件（required）
- 加分项（bonus）
- 破格警示（breaking）
- 古籍出处（source）

### 3. 四化系统 (`lib/ziwei/sihua.ts`)

- 天干四化对照表
- 禄权科忌飞星系统
- 各星曜四化含义

### 4. 合盘分析 (`lib/ziwei/heming-knowledge.ts`)

- 双盘比对逻辑
- 命盘互动分析
- 关系匹配度评估

### 5. 古籍原文 (`lib/classics/`)

| 文件 | 内容 |
|------|------|
| `gusuifu.ts` | 《骨髓赋》全文 |
| `quanji.ts` | 《紫微斗数全集》 |
| `quanshu.ts` | 《紫微斗数全书》 |

## 使用方式

### Python 调用示例

```python
import json

# 排盘输入
birth_info = {
    "year": 1990,
    "month": 5,
    "day": 15,
    "hour": 14,  # 未时
    "gender": "male"
}

# 调用排盘（需要TypeScript运行时或Python封装）
# 输出 ZiweiChart 结构
```

### 与命理智能体集成

```
用户请求：帮我排紫微斗数命盘
         ↓
指挥官调度：ziwei-doushu 智能体
         ↓
输出命盘数据 → 传给 mingli-enhanced-prediction
         ↓
交叉验证：紫微格局 + 八字格局
         ↓
面相智能体验证（如有照片）
```

## 数据规格

| 项目 | 说明 |
|------|------|
| 样本数量 | 518,400 条（需单独下载） |
| 总大小 | 5.5 GB（分3卷） |
| 体系 | 倪海夏《天纪》正统 |
| 内容 | 命盘JSON + 13主题解读 |

## 技术栈

- TypeScript
- Next.js 14
- iztro（排盘核心库）
- lunar-javascript（农历转换）

## 注意事项

1. **算法来源**：基于 iztro 开源库二次开发
2. **体系立场**：倪师正统，不使用飞星派工具
3. **古籍依据**：《紫微斗数全集》《紫微斗数全书》《骨髓赋》
4. **商业使用**：MIT许可，可商用，需保留署名

## 后续扩展

- [ ] 添加 Python 封装层（供 Hermes 直接调用）
- [ ] 下载 51.8万条样本数据到 D 盘
- [ ] 与面相智能体建立交叉验证机制
- [ ] 构建 RAG 检索知识库

---

*整合时间：2026-08-15*
*版本：v1.0*
*来源：https://github.com/Renhuai123/ziwei-doushu*
