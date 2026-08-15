#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""韦荣浩性格分析 - DOCX版本"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# 标题
title = doc.add_heading('韦荣浩性格分析报告', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

# 基本信息
doc.add_heading('一、命局信息', level=1)
info = doc.add_paragraph()
info.add_run('四柱：').bold = True
info.add_run('丙辰 甲午 甲辰 戊辰\n')
info.add_run('日主：').bold = True
info.add_run('甲木（身弱）\n')
info.add_run('特征：').bold = True
info.add_run('三辰自刑、食伤生财')

# 定调
doc.add_heading('二、性格定调', level=1)
p = doc.add_paragraph()
run = p.add_run('外柔内刚、思虑过重、务实肯干的人——表面温和，内心倔强，做事喜欢想清楚再做，但越想越累。')
run.bold = True

# 三层结构
doc.add_heading('三、性格三层分析', level=1)

doc.add_heading('第一层：日主底色', level=2)
p = doc.add_paragraph()
run = p.add_run('甲木本性：')
run.bold = True
p.add_run('参天大树，向上生长，直率善良，宁折不弯\n\n')
run = p.add_run('阳木特质：')
run.bold = True
p.add_run('外放、主动、有主见，不喜欢被人管着\n\n')
run = p.add_run('一句话画像：')
run.bold = True
p.add_run('一棵树上的枝桠——想往上长，但根基不稳，容易被风吹。')

doc.add_heading('第二层：十神塑造', level=2)
p = doc.add_paragraph()
run = p.add_run('最旺十神：食神（丙火）→ 聪明善表达，注重精神享受，有点理想主义\n')
p.add_run('透干十神：偏财（戊土）→ 对外务实，重视实际利益，会算计\n')
p.add_run('暗藏十神：比肩（甲木）→ 内心有竞争意识，不服输\n')
p.add_run('十神矛盾：食神生财 vs 身弱担财 → 想得多做得少，容易内耗\n\n')
run = p.add_run('五行分布：')
run.bold = True
p.add_run('木2个、火2个、土5个、金0个、水3个（藏干）\n')
p.add_run('主导五行：土（财星旺）→ 务实、稳重、重视物质基础\n')
p.add_run('缺失五行：金 → 缺乏决断力，容易优柔寡断\n')
p.add_run('相生相克：火生土 → 想法多但行动跟不上；土重木折 → 压力大，容易疲惫')

doc.add_heading('第三层：特殊格局', level=2)
run = p.add_run('三辰自刑：')
run.bold = True
p.add_run('——自己跟自己过不去\n')
p.add_run('• 想得多，做得少\n')
p.add_run('• 容易纠结、内耗\n')
p.add_run('• 决策时反复权衡，错过时机\n')
p.add_run('• 事后后悔"当初要是……"\n\n')
run = p.add_run('身弱财旺：')
run.bold = True
p.add_run('——有钱也存不住，容易大进大出')

# 人群位置
doc.add_heading('四、人群位置', level=1)
p = doc.add_paragraph()
p.add_run('在甲木日主的人里，他属于')
run = p.add_run('思虑型')
run.bold = True
p.add_run('——比一般人想得深，但也比一般人容易焦虑。\n\n')
run = p.add_run('与众不同之处：')
run.bold = True
p.add_run('三辰自刑是标志性特征，决定了他的一生会经历多次"自我较劲"。')

# 优缺点
doc.add_heading('五、先天优缺点', level=1)

p = doc.add_paragraph()
run = p.add_run('先天优点：\n')
run.bold = True
p.add_run('① 聪明善表达（食神透干）——能说会道，容易赢得他人信任\n')
p.add_run('② 务实稳重（偏财透干）——重视实际利益，不空谈\n')
p.add_run('③ 善良正直（甲木本性）——本质不坏，乐于助人\n')
p.add_run('④ 思考深入（三辰伏吟）——做事前会考虑周全\n\n')
run = p.add_run('先天短板：\n')
run.bold = True
p.add_run('① 优柔寡断（缺金）——决策慢，容易错过时机\n')
p.add_run('② 内耗严重（三辰自刑）——想多做少，事后后悔\n')
p.add_run('③ 压力过大（身弱财旺）——容易疲惫，需要休息\n')
p.add_run('④ 存钱困难（财库重叠）——大进大出，难有积蓄')

# 后来变化
doc.add_heading('六、大运对性格的影响', level=1)
p = doc.add_paragraph()
p.add_run('走喜用神大运（水木运）时性格会：\n')
p.add_run('• 戊戌大运（35-44岁）：印比帮身，变得稳重踏实\n')
p.add_run('• 己亥大运（45-54岁）：正印透干，思维更清晰，但冲动增多\n\n')
run = p.add_run('走忌神大运时性格会：\n')
run.bold = True
p.add_run('• 火旺运（如2026丙午年）：急躁、冲动、易怒\n')
p.add_run('• 土旺运：固执、钻牛角尖\n\n')
run = p.add_run('关键转折年：')
run.bold = True
p.add_run('55岁庚子大运——杀印相生，性格从此变得果断有力。')

# 总结
doc.add_heading('七、总结', level=1)
p = doc.add_paragraph()
run = p.add_run('这是一个"思虑型"的甲木人。\n\n')
run.bold = True
run = p.add_run('核心特质：')
run.bold = True
p.add_run('聪明但纠结，务实但内耗，善良但优柔。\n\n')
run = p.add_run('改进方向：')
run.bold = True
p.add_run('减少思虑，增加行动；多结交朋友（比肩帮身）；45岁后性格会逐渐稳重。')

# 保存
output_path = 'C:/Users/P15/Desktop/韦荣浩性格分析.docx'
doc.save(output_path)
print(f'已保存: {output_path}')
