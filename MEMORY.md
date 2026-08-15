# MEMORY.md - 工作环境记忆

## 系统架构
- **Hermes 路径**: C:/Users/P15/AppData/Local/hermes/
- **备份路径**: D:/hermes-backup/YYYYMMDD/
- **Gateway**: PID 13660 (default), PID 21380 (weixin-bazi)
- **模型**: deepseek-v4-flash (主), agnes-2.5-flash (备)

## 业务系统
- **福运堂**: 命理咨询 + 内容营销
- **福运堂 cron**: 每日文章/朋友圈推送/私教月报
- **平台接入**: 微信=default网关(iLink)、QQ+飞书=weixin-bazi网关

## 关键配置
- 智能体权限: QQ店主openid=4CD8628635D9321C060AC560FF7690DE
- API Server: 127.0.0.1:8649
- MemOS: 端口18800，Windows路径HERMES_HOME/memos-plugin/
- Agnes生图: apihub.agnes-ai.cn

## 工作流程
1. **配置修改**: 备份 → 修改 → 验证 → 回滚预案
2. **全量备份**: 每周或重大变更前后执行
3. **Skill 创建**: 复杂任务成功后立即沉淀为 skill
4. **自检流程**: 自动化任务交付前检查格式和质量

## 已验证流程
- 12 profile 配置修复（2026-08-07）
- 私教系统集成到 weixin-bazi 和 mingli
- QQ DSML 标签清理修复
- 全量备份 12,077 文件（2026-08-08）
- 通义万相页面打开

## 注意事项
- hermes config set 复杂对象写成 JSON 字符串避免 YAML 破坏
- patch 对 config.yaml 被拦截，修复须用 python yaml 读写
- WSL vhdx 在 D:\WSL\Ubuntu，不占 C 盘
