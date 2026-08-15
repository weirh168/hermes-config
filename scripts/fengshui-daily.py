#!/usr/bin/env python3
"""国学风水7平台内容生成 — Cron脚本"""
import os
from datetime import datetime

today = datetime.now().strftime("%Y-%m-%d")
output_dir = f"E:/课程/国学 内容/{today}"
os.makedirs(output_dir, exist_ok=True)

print(f"===FENGSHUI_CONTENT===")
print(f"===DATE==={today}")
print(f"===OUTPUT==={output_dir}")
print(f"===KB===" + "E:\\课程\\国学风水知识库\\{风水,八字,日课,笔记,文案素材}")
print(f"===STYLE===" + "兰志勇风格：形家风水、师曰体、历史故事开篇、案例穿插，文末不署名。口语化接地气，禁用玄虚营销话术，引经据典有出处。")
print(f"===IMAGE_DIR===" + "E:\\课程\\国学风水知识库\\图片及视频\\形气风水（阳宅）\\")
print(f"===IMAGE_RULE===" + "每篇至少4张配图（开头1+正文2+结尾1），从形气风水阳宅图库按主题匹配")
print(f"===PLATFORMS===7平台")
print(f"===TASK===" + """
生成以下7平台国学风水内容（兰志勇风格+配图）：

1. 抖音脚本（3条，15-50秒/条，含分镜表+即梦Prompt，9:16竖屏）
   - 钩子类型：反常识/冲突/实用技巧
   - 风水面：选房、办公桌布局、财位、卧室禁忌等
   - 每镜头：画面描述 + 口播文案 + 即梦AI Prompt

2. 快手脚本（3条，15-60秒/条，含分镜表+即梦Prompt，9:16竖屏）
   - 同抖音但更接地气、方言感、实用派
   - 风水面：居家风水实操、装修避坑

3. 小红书种草文案（2条，含标题+正文+标签）
   - 标题15字内+emoji+悬念
   - 正文3段式（痛点→方案→案例）
   - 配本地实拍图（从知识库匹配）

4. 公众号深度推文（1篇，2000-4000字）
   - 兰志勇体：历史故事/真实案例开篇 → 理论展开 → 配图佐证 → 实用建议
   - 配4张图（开头1+正文2+结尾1）

5. 视频号脚本+配文（1条，30-60秒，16:9横屏）
   - 品质感+人文调性，纪录片风格
   - 配文200字以内

6. 知乎专业回答（1篇，800-1500字）
   - 理性+专业+有据
   - 五段式深度分析

7. 头条文章（1篇，同步公众号推文改版）
   - 标题更猎奇/数字型
   - 内容与公众号相似但更短（1500-2500字）
""")
print(f"===SAVE===" + f"{output_dir}/{{平台}}_{{序号}}_{today}.md + .docx")

print(f"===POST_RUN===python C:/Users/P15/AppData/Local/hermes/scripts/fengshui-wechat-bridge.py")
print(f"===NOTE===最后一步运行以上命令推送微信")
