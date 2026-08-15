from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from pathlib import Path

# 创建文档
doc = Document()

# 设置中文字体
def set_chinese_font(run, font_name='宋体', size=12):
    run.font.name = font_name
    run.font.size = Pt(size)
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)

# 标题
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('南宁商品混凝土')
set_chinese_font(run, '黑体', 16)

title2 = doc.add_paragraph()
title2.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title2.add_run('购销合同书')
set_chinese_font(run, '黑体', 14)

# 合同编号
p = doc.add_paragraph()
run = p.add_run('合同编号：KTYX2026-0000-001')
set_chinese_font(run, '宋体', 12)

# 供方需方信息
info_lines = [
    ('供     方：', '广西凯腾混凝土有限公司'),
    ('需     方：', '广西永盛建设有限公司'),
    ('工程名称：', '青秀区长塘镇天堂村、洞江村、定西村基础设施提升以工代赈项目'),
    ('供货地点：', '南宁市'),
    ('签订时间：', '2026年    月    日'),
    ('签订地点：', '南宁市'),
]

for label, value in info_lines:
    p = doc.add_paragraph()
    run1 = p.add_run(label)
    set_chinese_font(run1, '宋体', 12)
    run2 = p.add_run(value)
    set_chinese_font(run2, '宋体', 12)

# 引言
intro = doc.add_paragraph()
intro.add_run('经供需方友好协商，同意就青秀区长塘镇天堂村、洞江村、定西村基础设施提升以工代赈项目建设，由广西永盛建设有限公司承建的位于南宁市青秀区长塘镇的上述项目的商品混凝土供应有关事宜订立以下合同条款，供需双方共同遵守。')
set_chinese_font(intro.runs[0], '宋体', 12)

# 一、价格及订货
h1 = doc.add_paragraph()
run = h1.add_run('一、价格及订货')
set_chinese_font(run, '宋体', 12)
run.bold = True

# 价格表
table = doc.add_table(rows=11, cols=6)
table.style = 'Table Grid'

headers = ['序号', '强度等级', '骨料', '单价(元/m3)', '订货量（m3）', '备     注']
header_cells = table.rows[0].cells
for i, text in enumerate(headers):
    header_cells[i].text = text
    for para in header_cells[i].paragraphs:
        for run in para.runs:
            set_chinese_font(run, '宋体', 10)

# 数据行
data = [
    ('1', 'C15', '碎石', '155', '', ''),
    ('2', 'C20', '碎石', '165', '', ''),
    ('3', 'C25', '碎石', '175', '', ''),
    ('4', 'C30', '碎石', '185', '', ''),
    ('5', 'C35', '碎石', '195', '', ''),
    ('6', 'C40', '碎石', '210', '', ''),
    ('7', 'C45', '碎石', '另议', '', ''),
    ('8', 'C50', '碎石', '另议', '', ''),
    ('9', 'C55', '碎石', '另议', '', ''),
    ('10', 'C60', '碎石', '另议', '', ''),
]

for i, row_data in enumerate(data):
    row = table.rows[i + 1].cells
    for j, text in enumerate(row_data):
        row[j].text = text
        for para in row[j].paragraphs:
            for run in para.runs:
                set_chinese_font(run, '宋体', 10)

# 备注内容
note_text = '''1、若一次泵送混凝土数量少于50m³，需使用38-49米汽车泵，则增加泵送台班费1500元/次；使用50米～56米汽车泵收取1800元/次；使用62米汽车泵收取2000元/次；使用地泵（含150米接管）一次泵送混凝土数量少于100m³，则增加泵送台班费2500元/次。
2、润泵砂浆按当次浇筑同等级混凝土单价计算，预拌商品砂浆在同标号混凝土单价基础上加100元/m³。
3、水下砼单价增加10元/m³、早强混凝土单价增加20元/m³。
4、石径5～10mm的混凝土单价增加30元/m³。
5、防水混凝土（P6～P8）单价增加10元/m³、（P10～P12）单价增加15元/m³、膨胀混凝土单价增加30元/m³，掺加抗裂纤维的混凝土单价增加30元/m³。
6、补偿收缩砼单价增加34元/m³、P8补偿收缩砼单价增加46元/m³。
7、掺加膨胀剂等外加材料的混凝土，若需方提供外加材料的，供方按混凝土数量加收3元/m³人工费。
8、如因原材料价格变动，价格作相应调整，以南宁地区水泥厂家出具的调价函为准，P.O42.5（散装）水泥每涨跌30元/吨时，相应混凝土单价每个等级涨跌10元/m³进行调整。
9、若指定使用2轴（6 m³）搅拌车则在此基础单价上增加20元/m³。'''

# 设置备注列宽度并添加内容
note_cell = table.rows[0].cells[5]
note_cell.text = '备     注'
for para in note_cell.paragraphs:
    for run in para.runs:
        set_chinese_font(run, '宋体', 10)

# 合并备注单元格（只设置第一行）
# 说明
p = doc.add_paragraph()
run = p.add_run('说明：以上单价为自卸单价及款内税金增值税专用发票（税率为13%），如泵送则增加10元/m3。')
set_chinese_font(run, '宋体', 10)

# 二、订货与发货方式
h2 = doc.add_paragraph()
run = h2.add_run('二、订货与发货方式：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、需方每次订货时，须提前24小时由负责人以书面或传真（短信、微信）方式通知供方（当一次订货量超过300m³时须提前48小时），以便供方做好原材料的准备工作及供应混凝土前的准备工作。通知中应明确浇筑时间、混凝土强度等级、坍落度、数量和浇筑部位等，遇有临时变更的，需方须提前4个小时通知供方，否则需方应对供方已出货的混凝土予以签认和结算。')
set_chinese_font(p.runs[0], '宋体', 12)

# 三、计量及校核签收
h3 = doc.add_paragraph()
run = h3.add_run('三、计量及校核签收：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、以供方发货单上标明的经需方人员签收的数量进行结算；每次供应的最后尾数由需方确定，只能报1次尾数（即只能有1车装载少于8m³），超过部分按车收取空载费[(8m³－实际装载量)×45元/m³]；单次订货少于混凝土车额定容积量时，同样收取空载费[(8m³-实际装载量)×45元/m³]。每立方米混凝土拌和物重量按2380㎏计，负误差不超过2%。如需方对供方计量有异议可以当场提出，以便双方校核，否则视为确认，需方也可对任意车次抽检，到双方认可的第三方地磅抽查，如供方送货单与该基数负误差超过2％时，则当次抽查的视为负误差，该批次混凝土则按超出部份折扣减负误差。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('2、需方签收人员：             结算人员             （身份证号码：                  ）若有变动需方需书面通知供方，否则视为认可供方发货单以及结算清单的数量、金额。')
set_chinese_font(p.runs[0], '宋体', 12)

# 四、结算、付款方式及期限
h4 = doc.add_paragraph()
run = h4.add_run('四、结算、付款方式及期限：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、按签收的数量进行结算，如需方没有按合同约定结算，未在结算单上签字或盖章，则以签收供方发货单（发货单）为结算凭证。同时供方有权停止继续供应。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('2、30天内无混凝土供应交易视为工程缓建或停建，从停止浇筑混凝土之日起，两个月内付清所有混凝土货款。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('3、如需方委托非合同单位代付货款给供方时，需方应出具委托付款证明书，并经代付单位盖章认可。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('4、本工程项目按：')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('□房建工程项目在天面梁板的混凝土浇筑前，必须办理已供应混凝土的结算手续，方能继续供应混凝土。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('□市政工程最后1000m3的混凝土浇筑前，必须办理已供应混凝土的结算手续，方能继续供应混凝土。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('5、按以下约定支付货款：')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('（1）供、需双方每月8日前核对上月供货数量、金额，核对无误后，供方应按双方确认的应付金额向需方提供合法、有效、足额的增值税专用发票，需方收到发票后15个工作日内支付上月结算款。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('（2）支付方式：采用银行转账支付。每次需方将货款直接通过银行转账到供方的对公账号，如需方用现金支付时直接交付供方财务部门。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('（3）如双方确认解除本合同时，需方在解除协议生效之日起30日内付清所有货款给供方。')
set_chinese_font(p.runs[0], '宋体', 12)

# 五、验收标准及方法
h5 = doc.add_paragraph()
run = h5.add_run('五、验收标准及方法：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、验收标准：按中华人民共和国国家标准GB/T14902-2012《预拌混凝土》进行验收。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('2、验收方法：以现场交货结果作为判定混凝土质量依据。具体做法为：由需方持证试验员在交货地点按照GB/T14902-2012《预拌混凝土》的要求制作试块，取样前通知供方试验人员到场确认，在搅拌车卸料过程中在卸料量的1/4至3/4之间进行，且应在砼到达现场40分钟内完成。坍落度检测应在混凝土运到交货地点时开始20分钟内完成，坍落度控制值按国标GB/T14902-2012《预拌混凝土》砼坍落度实测值与规定的坍落度之差值：50—90mm坍落度允许偏差±20mm，≥100mm坍落度允许偏差±30mm。其试块要按规范标准养护，抽样的模具及送检费用由需方承担。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('3、验收评定方法：混凝土强度或抗渗评定分别按GB/T50107-2010《混凝土强度检验评定标准》和JGJ/T193-2009《混凝土耐久性检验评定标准》的规定进行。如混凝土的试块评定为不合格，则经双方认可的有资质的检测单位进行鉴定。如确认因供方原因造成混凝土强度或抗渗等级达不到合同要求，因此而造成的直接经济损失由供方负责赔偿和支付鉴定费，属需方原因由需方负责。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('4、需方应在收到混凝土后7日内提出质量异议，逾期未提出视为合格。质量异议应以书面形式提出，并附相关检测报告。')
set_chinese_font(p.runs[0], '宋体', 12)

# 六、混凝土卸出
h6 = doc.add_paragraph()
run = h6.add_run('六、供方混凝土送达施工现场后，未经供方同意需方不能往混凝土中加入任何物质，并应尽快卸出搅拌车，如超过3小时仍不能卸出搅拌车，造成混凝土超过初凝时间报废时，属需方原因的需方必须签收，并负责安排场地卸出处理；属供方原因影响的则由供方负责。')
set_chinese_font(run, '宋体', 12)

# 七、双方责任
h7 = doc.add_paragraph()
run = h7.add_run('七、双方责任：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、泵送砼供方负责将混凝土泵送至指定工程部位并负责现场布管及卸管，但布管所需的架子及马凳由需方负责。固定泵送管的架子由需方架设及加固以满足混凝土泵送施工要求。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('2、需方负责布料及振捣成活，并协助处理每次混凝土浇筑完成后泵机剩余的混凝土。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('3、供货前需方应清理出满足供方车辆行走的道路，需方办理占道施工审批手续。做好现场管理工作，保证工地内道路畅顺、安全；水电及照明满足施工要求；在交货地点设立标志，安排专人指挥车辆；需方负责在工地出口处设立洗车平台并配备专人清洗车辆，确保供方车辆轮胎不带泥沙出工地，否则，承担由此引发的相关部门对供方车辆等设备的罚款；通知供方进场察看，供方确认以上条件成熟后方能进场。因道路或工作环境不良影响搅拌车通行安全或泵机施工安全时，供方有权拒绝送货。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('4、需方施工现场环境及安全设施必须符合国家及各级政府有关安全生产法规的要求。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('5、需方在开始供货前应提供详细施工进度计划给供方，以便供方安排生产及运输。')
set_chinese_font(p.runs[0], '宋体', 12)

# 八、争议解决
h8 = doc.add_paragraph()
run = h8.add_run('八、本合同未尽事宜，双方协商解决。如发生纠纷，在协商未果的情况下，可向合同签订地或被告所在地人民法院提起诉讼。')
set_chinese_font(run, '宋体', 12)

# 九、违约责任
h9 = doc.add_paragraph()
run = h9.add_run('九、违约责任：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、如供方不能按双方约定时间供货（除不可抗力外），每推迟一天，供方按需方当次要求供货金额的0.2%向需方支付违约金。但因需方原因（包括但不限于：未提前通知、现场条件不具备、验收不合格等）导致的供货延迟，供方不承担违约责任。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('2、如需方不能按合同约定的时间付款，供方有权暂（缓）停供混凝土，并推迟一天，需方按所欠款总额的0.2%向供方支付违约金，直至付清为止。需方欠付货款除了应当承担违约金之外，还应承担供方因追索货款而发生的所有费用，包括但不限于：诉讼相关费用、交通费、律师费、保全担保费、鉴定费等。供方有权终止合同。但需方逾期付款不超过15个工作日的，供方不得停止供货。')
set_chinese_font(p.runs[0], '宋体', 12)

# 十、合同份数
h10 = doc.add_paragraph()
run = h10.add_run('十、本合同一式四份，供需双方各执两份。本合同有效期为：双方代表签字之日起至本工程结束并付清货款之日止。')
set_chinese_font(run, '宋体', 12)

# 十一、其他约定事项
h11 = doc.add_paragraph()
run = h11.add_run('十一、其他约定事项：')
set_chinese_font(run, '宋体', 12)
run.bold = True

p = doc.add_paragraph()
p.add_run('1、搅拌车到工地后，卸料前需方现场签收人员必须核实交接单上所标明的强度等级、浇筑部位，一经签收视为确认；')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('2、需方资料管理员必须按时按照验收的要求，把准确的工程名称、浇筑部位及浇筑时间提供给供方（试验室），否则供方按照需方通知发料的记录提供资料，造成不能验收由需方负责；')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('3、本合同不得单方修改，如需修改必须经双方协商并加盖公章方有效；')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('4、发票不作为需方已付款凭证，需方在使用转账支票或网上银行支付混凝土款时，需在"用途"栏注明工程名称；')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('5、因本项目为政府以工代赈项目，如遇财政资金到位时间延迟，需方应及时书面通知供方，双方协商顺延付款期限，供方应予配合。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('6、质量异议期：需方应在收到混凝土后7日内提出质量异议，逾期未提出视为合格。质量异议应以书面形式提出，并附相关检测报告。')
set_chinese_font(p.runs[0], '宋体', 12)

p = doc.add_paragraph()
p.add_run('7、供方应确保混凝土质量符合国家标准及合同约定的技术要求，如因混凝土质量问题导致工程返工、加固等损失，由供方承担相应赔偿责任。')
set_chinese_font(p.runs[0], '宋体', 12)

# 空白行
doc.add_paragraph('（以下空白）')

# 签署栏
doc.add_paragraph()

# 创建签署表格
sign_table = doc.add_table(rows=1, cols=2)
sign_table.style = 'Table Grid'

# 需方栏
left_cell = sign_table.rows[0].cells[0]
left_cell.text = '''需     方

单位名称：广西永盛建设有限公司
单位地址：
签约代表：
身份证号码：
开户银行：
帐    号：
电    话：
签字日期：2026年    月     日'''

for para in left_cell.paragraphs:
    for run in para.runs:
        set_chinese_font(run, '宋体', 10)

# 供方栏
right_cell = sign_table.rows[0].cells[1]
right_cell.text = '''供     方

单位名称：广西凯腾混凝土有限公司
单位地址：南宁市邕宁区八鲤路357号
签约代表：
开户银行：中国工商银行股份有限公司南宁市五象支行
帐    号：2102116009300092863
电    话：0771-4267769
签字日期：2026年    月     日'''

for para in right_cell.paragraphs:
    for run in para.runs:
        set_chinese_font(run, '宋体', 10)

# 保存文件
desktop = Path.home() / 'Desktop'
output_path = desktop / '青秀区长塘镇以工代赈项目混凝土合同_需方修改版.docx'
doc.save(str(output_path))
print(f'合同已保存到: {output_path}')
