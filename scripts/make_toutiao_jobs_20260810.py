#!/usr/bin/env python3
"""生成今日两篇头条文章的 agnes 调用脚本（A=职场/B=婚姻金钱）"""
import re
from pathlib import Path

src = Path('agnes_llm_toutiao.py').read_text(encoding='utf-8')

userA = "写一篇今日头条爆款文章，主题：35岁职业危机/职业倦怠与失业焦虑，普通人如何提前准备。今日热点：女演员朱锐自曝破产失业。用这个热点事件开头引入职场话题，标题参考：'女演员自曝破产失业：比失业更可怕的，是35岁才看清这件事'。全文约1200字，按上述要求，活人感写法。"
userB = "写一篇今日头条爆款文章，主题：婚姻里的金钱观与财务安全感（谈钱不伤感情）。今日热点：男子离婚后留给前妻千万债务、程晓玥谈离婚。用这个热点事件开头引入婚姻金钱话题，标题参考：'离婚后留千万债务给她：感情散场前，最该做对的一件事'。全文约1200字，按上述要求，活人感写法。"

jobs = [
    ('agnes_toutiao_A_20260810.py', userA, 'E:/输出文章/内容发布/头条_35岁职业危机心理学_20260810.md'),
    ('agnes_toutiao_B_20260810.py', userB, 'E:/输出文章/内容发布/头条_婚姻金钱心理学_20260810.md'),
]

for name, user, out in jobs:
    txt = src
    txt = re.sub(r'USER = ".*?"', 'USER = ' + repr(user), txt, flags=re.S)
    txt = re.sub(r'out = Path\(r".*?"\)', 'out = Path(r"%s")' % out, txt)
    Path(name).write_text(txt, encoding='utf-8')
    print('written', name, '->', out)
