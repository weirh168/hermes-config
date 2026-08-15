#!/usr/bin/env python3
"""生成B文重试版（强化：1200字+互动引导）"""
import re
from pathlib import Path

src = Path('agnes_llm_toutiao.py').read_text(encoding='utf-8')

userB = "写一篇今日头条爆款文章，主题：婚姻里的金钱观与财务安全感（谈钱不伤感情）。今日热点：男子离婚后留给前妻千万债务、程晓玥谈离婚。用这个热点事件开头引入婚姻金钱话题，标题参考：'离婚后留千万债务给她：感情散场前，最该做对的一件事'。全文务必写到1200字左右，展开具体案例细节（数字/对话/时间线），不要写短。结尾必须用互动引导句式（例如'评论区聊聊你的答案'）。按上述要求，活人感写法。"
out = 'E:/输出文章/内容发布/头条_婚姻金钱心理学_20260810.md'

txt = src
txt = re.sub(r'USER = ".*?"', 'USER = ' + repr(userB), txt, flags=re.S)
txt = re.sub(r'out = Path\(r".*?"\)', 'out = Path(r"%s")' % out, txt)
Path('agnes_toutiao_B_retry_20260810.py').write_text(txt, encoding='utf-8')
print('written retry script')
