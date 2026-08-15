#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""韦荣浩八字一生分析报告 - DOCX版本"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import datetime

doc = Document()

# 标题
title = doc.add_heading('韦荣浩八字一生分析报告', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

# 基本信息
doc.add_heading('一、基本信息', level=1)
info = doc.add_paragraph()
info.add_run('公历出生：').bold = True
info.add_run('1976年6月21日 上午8时\n')
info.add_run('农历：').bold = True
info.add_run('丙辰年五月廿四日 辰时\n')
info.add_run('性别：').bold = True
info.add_run('男\n')
info.add_run('四柱：').bold = True
info.add_run('丙辰 甲午 甲辰 戊辰\n')
info.add_run('日主：').bold = True
info.add_run('甲木\n')
info.add_run('起运：').bold = True
info.add_run('5岁2个月，顺排\n')
info.add_run('当前：').bold = True
info.add_run('49岁（虚岁50），己亥大运（45-54岁）')

# 命局定调
doc.add_heading('二、命局定调', level=1)
p = doc.add_paragraph()
run = p.add_run('这是一个"三辰自刑、身弱财旺"的命局——')
run.bold = True
p.add_run('内心戏多，压力大，容易自己把自己困住。外面机会不少，但自己总觉得自己扛不住。\n\n核心矛盾：')
run = p.add_run('财官全在家内，想做自己的事，但身弱扛不住——')
run.bold = True
p.add_run('好比背着重物爬山，知道山顶有宝贝，但走两步就想歇。')

# 原局底色
doc.add_heading('三、原局底色', level=1)

doc.add_heading('日主强弱', level=2)
p = doc.add_paragraph()
p.add_run('甲木生于午月：火旺木焚，失令\n')
p.add_run('根气：辰中乙木藏根（弱根）\n')
p.add_run('比劫：月干甲木帮身1个\n')
run = p.add_run('结论：身弱，需水木帮身')
run.bold = True

doc.add_heading('十神分布', level=2)
table = doc.add_table(rows=5, cols=4)
table.style = 'Table Grid'
hdr = table.rows[0].cells
hdr[0].text = '柱'
hdr[1].text = '天干'
hdr[2].text = '十神'
hdr[3].text = '地支藏干'
data = [
    ('年', '丙', '食神', '辰→戊(偏财)乙(劫财)癸(正印)'),
    ('月', '甲', '比肩', '午→丁(伤官)己(正财)'),
    ('日', '甲', '日主', '辰→戊(偏财)乙(劫财)癸(正印)'),
    ('时', '戊', '偏财', '辰→戊(偏财)乙(劫财)癸(正印)')
]
for i, row_data in enumerate(data):
    row = table.rows[i+1].cells
    for j, text in enumerate(row_data):
        row[j].text = text

doc.add_paragraph()
p = doc.add_paragraph()
run = p.add_run('关键象义：\n')
run.bold = True
p.add_run('• ')
run = p.add_run('三辰自刑')
run.bold = True
p.add_run('：年、日、时地支都是辰——这是命局最大特征\n')
p.add_run('• 辰为水库，也是财库，三辰伏吟——财多但库不开，有钱也存不住\n')
p.add_run('• 丙火食神透年干——聪明善表达，但午月火旺，食神化泄日主\n')
p.add_run('• 戊土偏财透时干——晚来财，时柱代表晚景')

doc.add_heading('格局', level=2)
p = doc.add_paragraph()
p.add_run('伤官生偏财格：午火伤官旺于月令，生时干戊土偏财\n')
p.add_run('做功方式：比劫制财 + 食伤生财\n')
p.add_run('功神比例：0.43（中等层次）\n')
p.add_run('清浊：中等（3分）\n')
run = p.add_run('调候：甲乙木夏生无水，需水调候（降级标记）')
run.bold = True
p.add_run('\n\n财库分析：\n• 辰为财库，三辰伏吟——财库重叠\n• 财透天干，不算入墓——财源在外，但库在内部\n• 结论：能赚钱，但存钱难，容易"过手财"')

# 大运曲线
doc.add_heading('四、大运曲线', level=1)
table2 = doc.add_table(rows=8, cols=3)
table2.style = 'Table Grid'
hdr2 = table2.rows[0].cells
hdr2[0].text = '大运'
hdr2[1].text = '年龄'
hdr2[2].text = '运势特点'
dy_data = [
    ('乙未', '5-14岁', '正财透干，未土财星——少年家境一般，学业平顺'),
    ('丙申', '15-24岁', '七杀透干，申金禄地——青年拼搏期，压力与机遇并存'),
    ('丁酉', '25-34岁', '正官透干，酉金劫财——事业上升期，有贵人提携'),
    ('戊戌', '35-44岁', '偏印透干，戌土印星——中年积累期，稳中求进'),
    ('己亥', '45-54岁', '正印透干，亥水伤官——当前大运，变动与机遇并存'),
    ('庚子', '55-64岁', '七杀透干，子水伤官——晚年发力期，杀印相生'),
    ('辛丑', '65-74岁', '正官透干，丑土财星——晚景安稳，子孙有成')
]
for i, row_data in enumerate(dy_data):
    row = table2.rows[i+1].cells
    for j, text in enumerate(row_data):
        row[j].text = text

doc.add_paragraph()
run = doc.add_paragraph().add_run('一生运程：先苦后甘，中晚年渐入佳境')
run.bold = True

# 当前定位
doc.add_heading('五、当前定位（2026年，49岁）', level=1)
p = doc.add_paragraph()
p.add_run('大运：己亥（45-54岁）——正印透干，亥水伤官\n')
p.add_run('流年：2026丙午\n\n')
run = p.add_run('己亥大运特点：\n')
run.bold = True
p.add_run('• 己土正印透干——利学习、考证、积累资源\n')
p.add_run('• 亥水伤官藏壬甲——冲动命局，可能有变动\n')
p.add_run('• 亥辰半合水局——水为调候用神，利健康与思维\n\n')
run = p.add_run('2026丙午年：\n')
run.bold = True
p.add_run('• 丙火食神透干，午火伤官旺——事业上有表现机会\n')
p.add_run('• 流年丙火与年干丙火伏吟——可能有重复事件\n• 午火合寅木（命局无寅，但大运可能有）——感情或合作有变化\n\n')
run = p.add_run('建议：\n')
run.bold = True
p.add_run('1. 己亥大运利积累，不宜激进投资\n')
p.add_run('2. 2026年有表现机会，但注意健康（火旺克金）\n')
p.add_run('3. 重点经营人际关系（比肩帮身），多结交朋友')

# 人群位置
doc.add_heading('六、人群位置', level=1)
p = doc.add_paragraph()
p.add_run('同样甲木日主的人里，他属于')
run = p.add_run('中等偏上')
run.bold = True
p.add_run('。\n\n原因：\n')
p.add_run('• 身弱但有比肩帮身，不至于一败涂地\n')
p.add_run('• 三辰自刑是双刃剑：内耗严重，但也意味着思考深、准备足\n')
p.add_run('• 戊戌大运（35-44岁）积累扎实，己亥大运（45-54岁）开始释放\n\n')
run = p.add_run('特殊之处：\n')
run.bold = True
p.add_run('• 三辰自刑——这是命局的标志性特征，决定了他的一生会经历多次"自我较劲"\n')
p.add_run('• 财库重叠——有钱但存不住，容易大进大出')

# 未来走向
doc.add_heading('七、未来走向', level=1)
p = doc.add_paragraph()
run = p.add_run('接下来5年：\n')
run.bold = True
p.add_run('• 2026丙午：事业有表现机会，稳住\n')
p.add_run('• 2027丁未：平稳年，宜守\n')
p.add_run('• 2028戊申：好运年，申金帮身，可有所作为\n')
p.add_run('• 2029己酉：平稳年，酉金劫财帮身\n')
p.add_run('• 2030庚戌：变动年，戌冲辰——财库打开，吉凶看所藏\n\n')
run = p.add_run('关键转折：\n')
run.bold = True
p.add_run('• 55岁进入庚子大运：七杀透干，子水伤官——杀印相生，晚年发力\n• 这是人生第二个黄金期，适合发挥积累的资源')

# 婚姻简断
doc.add_heading('八、婚姻简断', level=1)
p = doc.add_paragraph()
p.add_run('• 日支辰土偏财坐夫妻宫——配偶务实，能持家\n')
p.add_run('• 三辰伏吟——感情可能有重复模式（如两次感情经历）\n')
p.add_run('• 夫妻宫辰土与月令午火半合——配偶与家庭关系密切\n\n')
run = p.add_run('提示：\n')
run.bold = True
p.add_run('• 己亥大运亥水冲动夫妻宫——45-54岁感情可能有波动\n')
p.add_run('• 2027丁未年，未合午——感情有转机')

# 健康提示
doc.add_heading('九、健康提示', level=1)
p = doc.add_paragraph()
p.add_run('• 火旺木焚——注意肝胆、神经系统\n')
p.add_run('• 三辰自刑——注意脾胃、消化系统\n')
run = p.add_run('• 2026丙午年，火旺克金——注意呼吸系统、皮肤\n\n')
run.bold = True
p.add_run('建议：\n• 多喝水，多吃绿色蔬菜\n• 定期体检，重点查肝胆、脾胃\n• 保持心情舒畅，避免过度思虑')

# 核心问题：三辰自刑
doc.add_heading('十、核心问题：三辰自刑', level=1)
p = doc.add_paragraph()
run = p.add_run('这是韦荣浩命局最核心的特征，需要单独展开：\n\n')
run.bold = True
run = p.add_run('什么是三辰自刑？\n')
run.bold = True
p.add_run('辰辰自刑，意思是"自己跟自己过不去"。表现为：\n')
p.add_run('• 想得多，做得少\n')
p.add_run('• 容易纠结、内耗\n')
p.add_run('• 决策时反复权衡，错过时机\n')
p.add_run('• 事后后悔"当初要是……"\n\n')
run = p.add_run('如何化解？\n')
run.bold = True
p.add_run('1. 行动优先：想到就做，不要等完美时机\n')
p.add_run('2. 减少信息：不要过度收集信息，容易越想越乱\n')
p.add_run('3. 找人商量：比肩（甲木）帮身，多听取朋友意见\n')
p.add_run('4. 运动出汗：火旺需要宣泄，运动是最好的出路')

# 总结
doc.add_heading('十一、总结', level=1)
p = doc.add_paragraph()
run = p.add_run('这是一个身弱财旺、三辰自刑的命局。\n\n')
run.bold = True
run = p.add_run('优势：\n')
run.bold = True
p.add_run('• 戊戌大运（35-44岁）积累扎实\n')
p.add_run('• 己亥大运（45-54岁）开始释放\n')
p.add_run('• 庚子大运（55-64岁）杀印相生，晚年发力\n\n')
run = p.add_run('劣势：\n')
run.bold = True
p.add_run('• 三辰自刑——内心戏多，容易内耗\n')
p.add_run('• 身弱扛不住财——有钱也存不住\n')
p.add_run('• 调候缺水——思维需要更清晰\n\n')
run = p.add_run('建议：\n')
run.bold = True
p.add_run('1. 适合自己做小生意，不适合打工\n')
p.add_run('2. 多结交朋友（比肩帮身），抱团取暖\n')
p.add_run('3. 45-54岁是关键期，稳扎稳打\n')
p.add_run('4. 55岁后迎来第二个黄金期')

# 保存
output_path = 'C:/Users/P15/Desktop/韦荣浩八字分析_一生分析.docx'
doc.save(output_path)
print(f'已保存: {output_path}')
