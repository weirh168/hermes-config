#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成优化版简历 DOCX 文件
"""

from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from datetime import datetime

def create_resume():
    """创建优化版简历"""
    doc = Document()
    
    # 设置默认字体
    style = doc.styles['Normal']
    style.font.name = '微软雅黑'
    style.font.size = Pt(10.5)
    
    # 标题
    title = doc.add_paragraph()
    title_run = title.add_run('韦荣浩')
    title_run.font.size = Pt(22)
    title_run.font.bold = True
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 副标题
    subtitle = doc.add_paragraph()
    sub_run = subtitle.add_run('目标岗位：市政技术总工 / 总工程师')
    sub_run.font.size = Pt(12)
    sub_run.font.color.rgb = None
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # 基本信息表格
    doc.add_heading('基本信息', level=1)
    table = doc.add_table(rows=5, cols=4)
    table.style = 'Table Grid'
    
    basic_info = [
        ['姓名', '韦荣浩', '性别', '男'],
        ['年龄', '50岁', '学历', '本科'],
        ['毕业院校', '南宁职业大学', '专业', '工程管理'],
        ['电话', '【待填写】', '邮箱', '【待填写】'],
        ['现居地', '【待填写】', '期望城市', '【待填写】']
    ]
    
    for i, row_data in enumerate(basic_info):
        row = table.rows[i]
        for j, cell_text in enumerate(row_data):
            cell = row.cells[j]
            cell.text = cell_text
            if j % 2 == 0:
                cell.paragraphs[0].runs[0].font.bold = True
    
    doc.add_paragraph()
    
    # 资质证书
    doc.add_heading('资质证书', level=1)
    cert_table = doc.add_table(rows=3, cols=3)
    cert_table.style = 'Table Grid'
    
    certs = [
        ['证书名称', '专业', '状态'],
        ['一级建造师', '市政工程', '正常'],
        ['高级工程师', '市政工程', '正常']
    ]
    
    for i, row_data in enumerate(certs):
        row = cert_table.rows[i]
        for j, cell_text in enumerate(row_data):
            cell = row.cells[j]
            cell.text = cell_text
            if i == 0:
                cell.paragraphs[0].runs[0].font.bold = True
            if j == 0 and i > 0:
                cell.paragraphs[0].runs[0].font.bold = True
    
    doc.add_paragraph()
    
    # 职业总结
    doc.add_heading('职业总结', level=1)
    summary = doc.add_paragraph()
    summary.add_run('15年以上市政工程管理经验，担任技术总工10年+。主持大型市政项目20余个，精通道路、桥梁、给排水、管网、综合管廊等市政专业。擅长技术管理、团队建设、成本控制、质量管理。具有丰富的项目管理经验和社会人脉资源。')
    
    doc.add_paragraph()
    
    # 工作经验
    doc.add_heading('工作经验', level=1)
    
    # 工作1
    doc.add_heading('一、广东基础工程集团有限公司', level=2)
    p = doc.add_paragraph()
    p.add_run('职位：技术总工\n').bold = True
    p.add_run('项目：江门台山易涝点综合治理项目\n')
    p.add_run('时间：20XX年X月 - 20XX年X月\n')
    p.add_run('地点：广东江门\n')
    
    doc.add_paragraph('主要工作：', style='Heading 3')
    works1 = [
        '编制和审核施工组织设计、专项施工方案，确保技术方案符合规范和设计要求',
        '组织图纸会审、技术交底，解决施工中的技术难题',
        '指导现场施工技术实施，监督技术标准、规范的执行',
        '处理设计变更和技术核定，制定质量控制计划',
        '落实安全生产技术措施，预防施工安全风险',
        '优化施工工艺和技术方案，降低施工成本',
        '负责工程技术资料的编制、审核及归档',
        '对接设计、监理、业主等单位，协调解决技术争议'
    ]
    for work in works1:
        doc.add_paragraph(work, style='List Bullet')
    
    doc.add_page_break()
    
    # 工作2
    doc.add_heading('二、坤宇建工集团有限公司', level=2)
    p = doc.add_paragraph()
    p.add_run('职位：技术总工\n').bold = True
    p.add_run('时间：20XX年X月 - 20XX年X月\n')
    p.add_run('地点：广西\n')
    
    doc.add_paragraph('主要项目：', style='Heading 3')
    projects2 = [
        '青秀湖公园排水改造工程',
        '五象新区堤园路、五象大道道路工程',
        '外环高速道路及道路护岸附属供水工程',
        '水岸豪园二期工程',
        '警宁区防洪堤一期工程',
        '南宁市西乡塘区污水直排口截流改造工程'
    ]
    for proj in projects2:
        doc.add_paragraph(proj, style='List Bullet')
    
    doc.add_paragraph('主要工作：', style='Heading 3')
    works2 = [
        '编制和审核施工组织设计、专项施工方案',
        '组织图纸会审、技术交底，解决施工中的技术难题',
        '指导现场施工技术实施，监督技术标准、规范的执行',
        '优化施工工艺和技术方案，降低施工成本',
        '指导施工员、质检员等岗位的技术工作',
        '组织技术培训，组织召开各专项会议'
    ]
    for work in works2:
        doc.add_paragraph(work, style='List Bullet')
    
    doc.add_page_break()
    
    # 工作3
    doc.add_heading('三、经典建设有限公司佛山分公司', level=2)
    p = doc.add_paragraph()
    p.add_run('职位：项目经理\n').bold = True
    p.add_run('时间：20XX年X月 - 20XX年X月\n')
    p.add_run('地点：佛山\n')
    
    doc.add_paragraph('主要项目：佛山沿海馨庭', style='Heading 3')
    p = doc.add_paragraph()
    p.add_run('项目性质：中档商住小区，配套建设保障性住房\n')
    p.add_run('建筑面积：X万平方米\n')
    p.add_run('主体建筑：X层\n')
    p.add_run('地下室：X层\n')
    
    doc.add_paragraph('主要工作：', style='Heading 3')
    works3 = [
        '负责项目部的日常管理，执行公司的各项管理制度',
        '组建项目管理团队，对各岗位人员进行面试、分工',
        '主持编制施工进度计划、资金计划',
        '做好进度、质量、成本、安全的管理工作',
        '对各专业分包商进行考察、评估',
        '对项目的工程成本等进行全面控制及监督管理'
    ]
    for work in works3:
        doc.add_paragraph(work, style='List Bullet')
    
    doc.add_page_break()
    
    # 核心技能
    doc.add_heading('核心技能', level=1)
    skills = [
        '市政道路设计施工',
        '桥梁工程技术',
        '给排水管网',
        '综合管廊',
        '施工组织设计编制',
        '技术方案优化',
        '团队管理（20-50人）',
        '成本控制',
        '质量管理',
        '安全管理',
        '竣工验收'
    ]
    for skill in skills:
        doc.add_paragraph(skill, style='List Bullet')
    
    doc.add_paragraph()
    
    # 自我评价
    doc.add_heading('自我评价', level=1)
    self_eval = doc.add_paragraph()
    self_eval.add_run('自信、稳重、积极、热情。具有丰富的项目管理经验，有一定的社会人脉资源。对工作认真负责，积极面对工作中的困难，勇于迎接新挑战。')
    
    doc.add_paragraph()
    
    # 联系方式
    doc.add_heading('联系方式', level=1)
    contact_table = doc.add_table(rows=3, cols=2)
    contact_table.style = 'Table Grid'
    
    contacts = [
        ['电话', '【待填写】'],
        ['微信', '【待填写】'],
        ['邮箱', '【待填写】']
    ]
    
    for i, (label, value) in enumerate(contacts):
        row = contact_table.rows[i]
        row.cells[0].text = label
        row.cells[1].text = value
        row.cells[0].paragraphs[0].runs[0].font.bold = True
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 生成时间
    footer = doc.add_paragraph()
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run(f'生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M")}')
    
    # 保存文件
    output_path = r'C:\Users\P15\AppData\Local\hermes\data\韦荣浩简历_优化版.docx'
    doc.save(output_path)
    print(f'✅ 简历已生成: {output_path}')
    return output_path

if __name__ == '__main__':
    create_resume()