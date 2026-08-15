# 指挥官智慧大脑配置

> 为 default profile 配备综合分析判断能力。

## 配置项

- 主模型：agnes-2.5-flash
- 备用模型：deepseek-v4-flash
- 技能：commander-brain（已钉选）

## 知识库路径

| 资源类型 | 路径 |
|---------|------|
| 易经资料 | E:/课程/国学风水知识库/08_易经资料/ |
| 周易课程 | E:/课程/国学风水知识库/33-用我30年的经历为你揭开周易的神秘-四书五经丶/ |
| 营销知识 | E:/课程/营销知识/ |
| 福运堂知识库 | E:/课程/福运堂知识库/ |
| 行业知识 | E:/课程/知识库/02_行业知识/ |
| 国学风水库 | E:/课程/国学风水知识库/ |

## 智慧大脑模块

| 模块 | 脚本 | 功能 |
|------|------|------|
| 知识图谱引擎 | scripts/commander-brain/knowledge_graph.py | FTS5检索 + 实体抽取 |
| 情感分析系统 | scripts/commander-brain/sentiment_analyzer.py | 舆情监测 + 情感识别 |
| 决策反馈学习 | scripts/commander-brain/decision_feedback.py | 决策记录 + 效果评估 |
| 决策工作流 | scripts/commander-brain/decision_workflow.py | 自动化决策流程 |
| NLP处理管道 | scripts/commander-brain/nlp_pipeline.py | 分词 + 实体识别 |
| 预测引擎 | scripts/commander-brain/prediction_engine.py | 趋势预测 + 推荐 |
| 仿真平台 | scripts/commander-brain/simulation_platform.py | Agent仿真 + 市场模拟 |
| 学习系统 | scripts/commander-brain/learning_system.py | 在线学习 + 强化学习 |
| 数据管道 | scripts/commander-brain/stream_processor.py | 轻量级数据流处理 |
| 图谱可视化 | scripts/commander-brain/visualize_graph.py | 图谱展示 + 统计 |
| 集成测试 | scripts/commander-brain/test_all.py | 系统测试 |
