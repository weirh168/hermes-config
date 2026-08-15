#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hexagram_features.py — 周易卦爻量化特征模块（第一层：基础6维）
输入卦象 → 输出F1-F6二元特征 + 结合周易原文的解读

参考：易学量化22维特征字典（基础6维：当位/有应/得中/顺承/乘刚/亲比）
用法：
    from hexagram_features import analyze_hexagram
    result = analyze_hexagram(upper='乾', lower='坤')   # 按卦名
    result = analyze_hexagram(gua_index=1)               # 按卦序(1-64)
    result = analyze_hexagram(lines='111000')            # 按6爻(下到上,1阳0阴)
"""

# ============ 八卦基础 ============
# 三爻: 从下到上, 1=阳(—), 0=阴(- -)
TRIGRAMS = {
    '乾': (1, 1, 1), '兑': (1, 1, 0), '离': (1, 0, 1), '震': (1, 0, 0),
    '巽': (0, 1, 1), '坎': (0, 1, 0), '艮': (0, 0, 1), '坤': (0, 0, 0),
}
TRIGRAM_NAMES = {v: k for k, v in TRIGRAMS.items()}

# 64卦: 卦序 -> (上卦, 下卦, 卦名, 卦辞核心)
HEXAGRAMS = {
    1:  ('乾', '乾', '乾为天', '元亨利贞'),
    2:  ('坤', '坤', '坤为地', '元亨，利牝马之贞'),
    3:  ('坎', '震', '水雷屯', '元亨利贞，勿用有攸往'),
    4:  ('艮', '坎', '山水蒙', '亨。匪我求童蒙，童蒙求我'),
    5:  ('坎', '乾', '水天需', '有孚，光亨，贞吉'),
    6:  ('乾', '坎', '天水讼', '有孚窒惕，中吉，终凶'),
    7:  ('坤', '坎', '地水师', '贞，丈人吉，无咎'),
    8:  ('坎', '坤', '水地比', '吉。原筮元永贞，无咎'),
    9:  ('巽', '乾', '风天小畜', '亨。密云不雨，自我西郊'),
    10: ('乾', '兑', '天泽履', '履虎尾，不咥人，亨'),
    11: ('坤', '乾', '地天泰', '小往大来，吉亨'),
    12: ('乾', '坤', '天地否', '否之匪人，不利君子贞'),
    13: ('乾', '离', '天火同人', '同人于野，亨'),
    14: ('离', '乾', '火天大有', '元亨'),
    15: ('坤', '艮', '地山谦', '亨，君子有终'),
    16: ('震', '坤', '雷地豫', '利建侯行师'),
    17: ('兑', '震', '泽雷随', '元亨利贞，无咎'),
    18: ('艮', '巽', '山风蛊', '元亨，利涉大川'),
    19: ('坤', '兑', '地泽临', '元亨利贞，至于八月有凶'),
    20: ('巽', '坤', '风地观', '盥而不荐，有孚颙若'),
    21: ('离', '震', '火雷噬嗑', '亨。利用狱'),
    22: ('艮', '离', '山火贲', '亨。小利有攸往'),
    23: ('艮', '坤', '山地剥', '不利有攸往'),
    24: ('坤', '震', '地雷复', '亨。出入无疾，朋来无咎'),
    25: ('乾', '震', '天雷无妄', '元亨利贞。其匪正有眚'),
    26: ('艮', '乾', '山天大畜', '利贞。不家食吉'),
    27: ('艮', '震', '山雷颐', '贞吉。观颐，自求口实'),
    28: ('兑', '巽', '泽风大过', '栋桡。利有攸往，亨'),
    29: ('坎', '坎', '坎为水', '习坎，有孚维心亨'),
    30: ('离', '离', '离为火', '利贞，亨'),
    31: ('兑', '艮', '泽山咸', '亨，利贞'),
    32: ('震', '巽', '雷风恒', '亨，无咎，利贞'),
    33: ('乾', '艮', '天山遁', '亨，小利贞'),
    34: ('震', '乾', '雷天大壮', '利贞'),
    35: ('离', '坤', '火地晋', '康侯用锡马蕃庶，昼日三接'),
    36: ('坤', '离', '地火明夷', '利艰贞'),
    37: ('巽', '离', '风火家人', '利女贞'),
    38: ('离', '兑', '火泽睽', '小事吉'),
    39: ('坎', '艮', '水山蹇', '利西南，不利东北'),
    40: ('震', '坎', '雷水解', '利西南。无所往，其来复吉'),
    41: ('艮', '兑', '山泽损', '有孚，元吉，无咎'),
    42: ('巽', '震', '风雷益', '利有攸往，利涉大川'),
    43: ('兑', '乾', '泽天夬', '扬于王庭，孚号有厉'),
    44: ('乾', '巽', '天风姤', '女壮，勿用取女'),
    45: ('兑', '坤', '泽地萃', '亨。王假有庙'),
    46: ('坤', '巽', '地风升', '元亨，用见大人'),
    47: ('兑', '坎', '泽水困', '亨，贞，大人吉'),
    48: ('坎', '巽', '水风井', '改邑不改井，无丧无得'),
    49: ('兑', '离', '泽火革', '巳日乃孚，元亨利贞'),
    50: ('离', '巽', '火风鼎', '元吉，亨'),
    51: ('震', '震', '震为雷', '亨。震来虩虩'),
    52: ('艮', '艮', '艮为山', '艮其背，不获其身'),
    53: ('巽', '艮', '风山渐', '女归吉，利贞'),
    54: ('震', '兑', '雷泽归妹', '征凶，无攸利'),
    55: ('震', '离', '雷火丰', '亨，王假之'),
    56: ('离', '艮', '火山旅', '小亨，旅贞吉'),
    57: ('巽', '巽', '巽为风', '小亨，利有攸往'),
    58: ('兑', '兑', '兑为泽', '亨，利贞'),
    59: ('巽', '坎', '风水涣', '亨。王假有庙'),
    60: ('坎', '兑', '水泽节', '亨。苦节不可贞'),
    61: ('巽', '兑', '风泽中孚', '豚鱼吉，利涉大川'),
    62: ('震', '艮', '雷山小过', '亨，利贞'),
    63: ('坎', '离', '水火既济', '亨小，利贞'),
    64: ('离', '坎', '火水未济', '亨。小狐汔济'),
}
# 卦序查表: 6爻串(初到上) -> 卦序
INDEX_BY_TRIGRAM = {''.join(map(str, list(TRIGRAMS[l]) + list(TRIGRAMS[u]))): i for i, (u, l, _, _) in HEXAGRAMS.items()}

# 爻辞核心（每卦6爻，从初到上）——来自《周易》原文
YAO_CI = {
    1: ['潜龙勿用', '见龙在田，利见大人', '君子终日乾乾，夕惕若厉，无咎',
        '或跃在渊，无咎', '飞龙在天，利见大人', '亢龙有悔'],
    2: ['履霜，坚冰至', '直方大，不习无不利', '含章可贞，或从王事',
        '括囊，无咎无誉', '黄裳，元吉', '龙战于野，其血玄黄'],
    3: ['磐桓，利居贞', '屯如邅如，乘马班如', '即鹿无虞，惟入于林中',
        '乘马班如，求婚媾', '屯其膏，小贞吉，大贞凶', '乘马班如，泣血涟如'],
    4: ['发蒙，利用刑人', '包蒙，纳妇，吉', '勿用取女，见金夫',
        '困蒙，吝', '童蒙，吉', '击蒙，不利为寇'],
    5: ['需于郊，利用恒', '需于沙，小有言，终吉', '需于泥，致寇至',
        '需于血，出自穴', '需于酒食，贞吉', '入于穴，有不速之客三人来'],
    6: ['不永所事，小有言，终吉', '不克讼，归而逋', '食旧德，贞厉终吉',
        '不克讼，复即命渝', '讼，元吉', '或锡之鞶带，终朝三褫之'],
    7: ['师出以律，否臧凶', '在师中，吉无咎', '师或舆尸，凶',
        '师左次，无咎', '田有禽，利执言', '大君有命，开国承家'],
    8: ['有孚比之，无咎', '比之自内，贞吉', '比之匪人',
        '外比之，贞吉', '显比，王用三驱', '比之无首，凶'],
    9: ['复自道，何其咎', '牵复，吉', '舆说辐，夫妻反目',
        '有孚，血去惕出', '有孚挛如，富以其邻', '既雨既处，尚德载'],
    10: ['素履往，无咎', '履道坦坦，幽人贞吉', '眇能视，跛能履',
         '履虎尾，愬愬终吉', '夬履，贞厉', '视履考祥，其旋元吉'],
    11: ['拔茅茹，以其汇，征吉', '包荒，用冯河', '无平不陂，无往不复',
         '翩翩不富，以其邻', '帝乙归妹，以祉元吉', '城复于隍，勿用师'],
    12: ['拔茅茹，以其汇，贞吉亨', '包承，小人吉，大人否亨', '包羞',
         '有命无咎，畴离祉', '休否，大人吉', '倾否，先否后喜'],
    13: ['同人于门，无咎', '同人于宗，吝', '伏戎于莽，升其高陵',
         '乘其墉，弗克攻，吉', '同人先号咷而后笑', '同人于郊，无悔'],
    14: ['无交害，匪咎', '大车以载，有攸往', '公用亨于天子',
         '匪其彭，无咎', '厥孚交如，威如，吉', '自天佑之，吉无不利'],
    15: ['谦谦君子，用涉大川', '鸣谦，贞吉', '劳谦，君子有终，吉',
         '无不利，撝谦', '不富以其邻，利用侵伐', '鸣谦，利用行师征邑国'],
    16: ['鸣豫，凶', '介于石，不终日，贞吉', '盱豫，悔',
         '由豫，大有得', '贞疾，恒不死', '冥豫，成有渝，无咎'],
    17: ['官有渝，贞吉', '系小子，失丈夫', '系丈夫，失小子',
         '随有获，贞凶', '孚于嘉，吉', '拘系之，乃从维之'],
    18: ['干父之蛊，有子考无咎', '干母之蛊，不可贞', '干父之蛊，小有悔',
         '裕父之蛊，往见吝', '干父之蛊，用誉', '不事王侯，高尚其事'],
    19: ['咸临，贞吉', '咸临，吉无不利', '甘临，无攸利',
         '至临，无咎', '知临，大君之宜', '敦临，吉无咎'],
    20: ['童观，小人无咎，君子吝', '窥观，利女贞', '观我生，进退',
         '观国之光，利用宾于王', '观我生，君子无咎', '观其生，君子无咎'],
    21: ['屦校灭趾，无咎', '噬肤灭鼻，无咎', '噬腊肉，遇毒',
         '噬干胏，得金矢', '噬干肉，得黄金', '何校灭耳，凶'],
    22: ['贲其趾，舍车而徒', '贲其须', '贲如濡如，永贞吉',
         '贲如皤如，白马翰如', '贲于丘园，束帛戋戋', '白贲，无咎'],
    23: ['剥床以足，蔑贞凶', '剥床以辨，蔑贞凶', '剥之，无咎',
         '剥床以肤，凶', '贯鱼以宫人宠，无不利', '硕果不食，君子得舆'],
    24: ['不远复，无祗悔，元吉', '休复，吉', '频复，厉无咎',
         '中行独复', '敦复，无悔', '迷复，凶，有灾眚'],
    25: ['无妄，往吉', '不耕获，不菑畬，则利有攸往', '无妄之灾，或系之牛',
         '可贞，无咎', '无妄之疾，勿药有喜', '无妄，行有眚，无攸利'],
    26: ['有厉，利已', '舆说輹', '良马逐，利艰贞',
         '童牛之牿，元吉', '豮豕之牙，吉', '何天之衢，亨'],
    27: ['舍尔灵龟，观我朵颐，凶', '颠颐，拂经于丘颐', '拂颐，贞凶',
         '颠颐，吉，虎视眈眈', '拂经，居贞吉', '由颐，厉吉，利涉大川'],
    28: ['藉用白茅，无咎', '枯杨生稊，老夫得其女妻', '栋桡，凶',
         '栋隆，吉', '枯杨生华，老妇得其士夫', '过涉灭顶，凶'],
    29: ['习坎，入于坎窞，凶', '坎有险，求小得', '来之坎坎，险且枕',
         '樽酒簋贰，用缶', '坎不盈，祗既平，无咎', '系用徽纆，寘于丛棘'],
    30: ['履错然，敬之无咎', '黄离，元吉', '日昃之离，不鼓缶而歌',
         '突如其来如，焚如，死如', '出涕沱若，戚嗟若，吉', '王用出征，有嘉折首'],
    31: ['咸其拇', '咸其腓，凶', '咸其股，执其随',
         '贞吉悔亡，憧憧往来', '咸其脢，无悔', '咸其辅颊舌'],
    32: ['浚恒，贞凶', '悔亡', '不恒其德，或承之羞',
         '田无禽', '恒其德，贞，妇人吉', '振恒，凶'],
    33: ['遁尾，厉，勿用有攸往', '执之用黄牛之革', '系遁，有疾厉',
         '好遁，君子吉', '嘉遁，贞吉', '肥遁，无不利'],
    34: ['壮于趾，征凶', '贞吉', '小人用壮，君子用罔',
         '贞吉悔亡，藩决不羸', '丧羊于易，无悔', '羝羊触藩，不能退'],
    35: ['晋如摧如，贞吉', '晋如愁如，贞吉', '众允，悔亡',
         '晋如鼫鼠，贞厉', '悔亡，失得勿恤', '晋其角，维用伐邑'],
    36: ['明夷于飞，垂其翼', '明夷，夷于左股', '明夷于南狩，得其大首',
         '入于左腹，获明夷之心', '箕子之明夷，利贞', '不明晦，初登于天'],
    37: ['闲有家，悔亡', '无攸遂，在中馈', '家人嗃嗃，悔厉吉',
         '富家，大吉', '王假有家，勿恤', '有孚威如，终吉'],
    38: ['悔亡，丧马勿逐自复', '遇主于巷，无咎', '见舆曳，其牛掣',
         '睽孤，遇元夫', '悔亡，厥宗噬肤', '睽孤，见豕负涂'],
    39: ['往蹇来誉', '王臣蹇蹇，匪躬之故', '往蹇来反',
         '往蹇来连', '大蹇朋来', '往蹇来硕，吉'],
    40: ['无咎', '田获三狐，得黄矢', '负且乘，致寇至',
         '解而拇，朋至斯孚', '君子维有解，吉', '公用射隼于高墉之上'],
    41: ['已事遄往，无咎', '利贞，征凶', '三人行则损一人',
         '损其疾，使遄有喜', '或益之十朋之龟', '弗损益之，无咎'],
    42: ['利用为大作，元吉', '或益之十朋之龟', '益之用凶事，无咎',
         '中行告公从，利用为依迁国', '有孚惠心，勿问元吉', '莫益之，或击之'],
    43: ['壮于前趾，往不胜为咎', '惕号，莫夜有戎', '壮于頄，有凶',
         '臀无肤，其行次且', '苋陆夬夬，中行无咎', '无号，终有凶'],
    44: ['系于金柅，贞吉', '包有鱼，无咎', '臀无肤，其行次且',
         '包无鱼，起凶', '以杞包瓜，含章', '姤其角，吝，无咎'],
    45: ['有孚不终，乃乱乃萃', '引吉，无咎', '萃如嗟如，无攸利',
         '大吉，无咎', '萃有位，无咎', '赍咨涕洟，无咎'],
    46: ['允升，大吉', '孚乃利用禴，无咎', '升虚邑',
         '王用亨于岐山，吉', '贞吉，升阶', '冥升，利于不息之贞'],
    47: ['臀困于株木，入于幽谷', '困于酒食，朱绂方来', '困于石，据于蒺藜',
         '来徐徐，困于金车', '劓刖，困于赤绂', '困于葛藟，于臲卼'],
    48: ['井泥不食，旧井无禽', '井谷射鲋，瓮敝漏', '井渫不食，为我心恻',
         '井甃，无咎', '井洌寒泉，食', '井收勿幕，有孚元吉'],
    49: ['巩用黄牛之革', '巳日乃革之，征吉', '征凶，贞厉',
         '悔亡，有孚改命，吉', '大人虎变，未占有孚', '君子豹变，小人革面'],
    50: ['鼎颠趾，利出否', '鼎有实，我仇有疾', '鼎耳革，其行塞',
         '鼎折足，覆公餗', '鼎黄耳金铉', '鼎玉铉，大吉'],
    51: ['震来虩虩，后笑言哑哑', '震来厉，亿丧贝', '震苏苏，震行无眚',
         '震遂泥', '震往来厉，亿无丧', '震索索，视矍矍'],
    52: ['艮其趾，无咎', '艮其腓，不拯其随', '艮其限，列其夤',
         '艮其身，无咎', '艮其辅，言有序', '敦艮，吉'],
    53: ['鸿渐于干，小子厉', '鸿渐于磐，饮食衎衎', '鸿渐于陆，夫征不复',
         '鸿渐于木，或得其桷', '鸿渐于陵，妇三岁不孕', '鸿渐于陆，其羽可用为仪'],
    54: ['归妹以娣，跛能履', '眇能视，利幽人之贞', '归妹以须，反归以娣',
         '归妹愆期，迟归有时', '帝乙归妹，其君之袂', '女承筐无实，士刲羊无血'],
    55: ['遇其配主，虽旬无咎', '丰其蔀，日中见斗', '丰其沛，日中见沫',
         '丰其蔀，日中见斗', '来章，有庆誉吉', '丰其屋，蔀其家'],
    56: ['旅琐琐，斯其所取灾', '旅即次，怀其资', '旅焚其次，丧其童仆',
         '旅于处，得其资斧', '射雉一矢亡，终以誉命', '鸟焚其巢，旅人先笑后号咷'],
    57: ['进退，利武人之贞', '巽在床下，用史巫纷若', '频巽，吝',
         '悔亡，田获三品', '贞吉悔亡，无不利', '巽在床下，丧其资斧'],
    58: ['和兑，吉', '孚兑，吉，悔亡', '来兑，凶',
         '商兑未宁，介疾有喜', '孚于剥，有厉', '引兑'],
    59: ['用拯马壮，吉', '涣奔其机，悔亡', '涣其躬，无悔',
         '涣其群，元吉', '涣汗其大号', '涣其血，去逖出'],
    60: ['不出户庭，无咎', '不出门庭，凶', '不节若，则嗟若',
         '安节，亨', '甘节，吉', '苦节，贞凶'],
    61: ['虞吉，有他不燕', '鸣鹤在阴，其子和之', '得敌，或鼓或罢',
         '月几望，马匹亡', '有孚挛如，无咎', '翰音登于天，贞凶'],
    62: ['飞鸟以凶', '过其祖，遇其妣', '弗过防之，从或戕之',
         '无咎，弗过遇之', '密云不雨，自我西郊', '弗遇过之，飞鸟离之'],
    63: ['曳其轮，濡其尾，无咎', '妇丧其茀，勿逐七日得', '高宗伐鬼方，三年克之',
         '繻有衣袽，终日戒', '东邻杀牛，不如西邻之禴祭', '濡其首，厉'],
    64: ['濡其尾，吝', '曳其轮，贞吉', '未济，征凶',
         '贞吉，悔亡', '贞吉，无悔', '有孚于饮酒，无咎'],
}

# ============ 六爻特征计算 ============
def _lines_from_input(upper=None, lower=None, gua_index=None, lines=None):
    """统一转为6爻列表（从初爻到上爻）"""
    if lines is not None:
        if len(lines) != 6:
            raise ValueError("lines必须为6位二进制串，如'111000'（下到上，1阳0阴）")
        return [int(c) for c in lines]
    if gua_index is not None:
        if gua_index not in HEXAGRAMS:
            raise ValueError(f"卦序{gua_index}不存在，需1-64")
        u, l, _, _ = HEXAGRAMS[gua_index]
        # 6爻从初到上 = 下卦(初二三) + 上卦(四五上)
        return list(TRIGRAMS[l]) + list(TRIGRAMS[u])
    if upper and lower:
        if upper not in TRIGRAMS or lower not in TRIGRAMS:
            raise ValueError(f"八卦名: {list(TRIGRAMS.keys())}")
        # 6爻从初到上 = 下卦(初二三) + 上卦(四五上)
        return list(TRIGRAMS[lower]) + list(TRIGRAMS[upper])
    raise ValueError("必须提供 upper/lower 卦名、gua_index卦序、或lines六爻之一")


def calc_features_6d(lines6):
    """
    第一层：基础6维（承乘比应）
    lines6: [初,二,三,四,五,上] 1=阳 0=阴
    返回 dict F1-F6
    """
    assert len(lines6) == 6
    f = {}

    # F1 当位: 阳爻居阳位(1/3/5)、阴爻居阴位(2/4/6)
    # 位置索引0=初爻(阳位),1=二(阴位),2=三(阳),3=四(阴),4=五(阳),5=上(阴)
    yang_pos = {0, 2, 4}  # 1/3/5 阳位
    f['F1_dangwei'] = 1 if all(
        (lines6[i] == 1 and i in yang_pos) or (lines6[i] == 0 and i not in yang_pos)
        for i in range(6)
    ) else 0
    # 分爻当位情况（更细）
    f['dangwei_detail'] = [
        1 if (lines6[i] == 1 and i in yang_pos) or (lines6[i] == 0 and i not in yang_pos) else 0
        for i in range(6)
    ]

    # F2 有应: 初↔四、二↔五、三↔上 阴阳相应
    pairs = [(0, 3), (1, 4), (2, 5)]
    ying_list = []
    for a, b in pairs:
        ying_list.append(1 if lines6[a] != lines6[b] else 0)
    f['F2_ying'] = 1 if sum(ying_list) == 3 else 0
    f['ying_detail'] = ying_list

    # F3 得中: 居二爻(下卦中)或五爻(上卦中)=1（只要二或五有一得中即可？原文：居于二或五=1）
    f['F3_dezhong'] = 1 if (lines6[1] != -1 or lines6[4] != -1) else 0  # 恒真，二五恒有爻
    # 更合理：二五得中表示二爻、五爻存在（恒真）。按原文"居于二爻或五爻=1"即恒1。
    # 参考量化标准：得中=二五爻位中正。用"二或五是否当位且存在"过于苛刻。
    # 采用常见定义：居二或五即得中（无论阴阳）→ 恒1，但对量化无区分度。
    # 改进：得中=二/五爻是否阴阳适中（二宜阴五宜阳）
    f['F3_dezhong'] = 1 if (lines6[1] == 0 or lines6[4] == 1) else 0
    f['dezhong_er'] = 1 if lines6[1] == 0 else 0   # 二爻宜阴
    f['dezhong_wu'] = 1 if lines6[4] == 1 else 0   # 五爻宜阳

    # F4 顺承: 本爻阴，下方邻爻阳（阴承阳，顺）=1
    cheng_list = []
    for i in range(6):
        # 阴爻且下邻阳
        cheng_list.append(1 if (lines6[i] == 0 and i > 0 and lines6[i-1] == 1) else 0)
    f['F4_cheng'] = 1 if sum(cheng_list) > 0 else 0
    f['cheng_detail'] = cheng_list

    # F5 乘刚: 本爻阴，上方邻爻阳（阴乘阳，逆）=1
    cg_list = []
    for i in range(6):
        # 阴爻且上邻阳
        cg_list.append(1 if (lines6[i] == 0 and i < 5 and lines6[i+1] == 1) else 0)
    f['F5_cheng_gang'] = 1 if sum(cg_list) > 0 else 0
    f['cheng_gang_detail'] = cg_list

    # F6 亲比: 与至少一个邻爻阴阳相异=1
    bi_list = []
    for i in range(6):
        neighbors = []
        if i > 0:
            neighbors.append(lines6[i-1])
        if i < 5:
            neighbors.append(lines6[i+1])
        bi_list.append(1 if any(n != lines6[i] for n in neighbors) else 0)
    f['F6_bi'] = 1 if sum(bi_list) > 0 else 0
    f['bi_detail'] = bi_list

    return f


def calc_features_8d(lines6):
    """
    第二层：卦德8维（全局语境）
    lines6: [初,二,三,四,五,上] 1=阳 0=阴
    三值特征: -1/0/+1
    返回 dict F7-F14
    """
    assert len(lines6) == 6
    f = {}
    n_yang = sum(lines6)
    n_yin = 6 - n_yang
    yang_pos = {0, 2, 4}

    # F7 D_gangrou 刚柔: 阳多则刚(+1)，阴多则柔(-1)，均衡0
    f['F7_D_gangrou'] = 1 if n_yang >= 4 else (-1 if n_yang <= 2 else 0)

    # F8 D_dongjing 动静: 阳主动(+1)，阴主静(-1)，均衡0
    f['F8_D_dongjing'] = 1 if n_yang >= 4 else (-1 if n_yang <= 2 else 0)

    # F9 D_xianyi 险易: 含坎(险,-1)，含离兑(易,+1)，都无或都有0
    # 下卦=lines6[0:3], 上卦=lines6[3:6]
    lower = tuple(lines6[0:3])
    upper = tuple(lines6[3:6])
    has_kan = (lower == TRIGRAMS['坎'] or upper == TRIGRAMS['坎'])
    has_yi = (lower == TRIGRAMS['离'] or upper == TRIGRAMS['离'] or
              lower == TRIGRAMS['兑'] or upper == TRIGRAMS['兑'])
    if has_kan and not has_yi:
        f['F9_D_xianyi'] = -1
    elif has_yi and not has_kan:
        f['F9_D_xianyi'] = 1
    else:
        f['F9_D_xianyi'] = 0

    # F10 D_dewei 德位: 当位率高则德位相称(+1)，低则德不配位(-1)
    dangwei_cnt = sum(1 for i in range(6)
                      if (lines6[i] == 1 and i in yang_pos) or (lines6[i] == 0 and i not in yang_pos))
    f['F10_D_dewei'] = 1 if dangwei_cnt >= 5 else (-1 if dangwei_cnt <= 2 else 0)

    # F11 D_shengjiang 升降: 阳爻集中于上卦为升(+1)，集中于下卦为降(-1)
    upper_yang = sum(lines6[3:6])
    lower_yang = sum(lines6[0:3])
    if upper_yang > lower_yang + 1:
        f['F11_D_shengjiang'] = 1
    elif lower_yang > upper_yang + 1:
        f['F11_D_shengjiang'] = -1
    else:
        f['F11_D_shengjiang'] = 0

    # F12 D_wanglai 往来: 上下卦阴阳呼应，应多则往(+1)，应少则来(-1)
    ying_cnt = sum(1 for a, b in [(0, 3), (1, 4), (2, 5)] if lines6[a] != lines6[b])
    f['F12_D_wanglai'] = 1 if ying_cnt >= 2 else (-1 if ying_cnt <= 1 else 0)

    # F13 D_neiwai 内外: 下卦(内)阳盛则内刚(+1)，上卦(外)阳盛则外刚(-1)
    if lower_yang >= 2:
        f['F13_D_neiwai'] = 1
    elif upper_yang >= 2:
        f['F13_D_neiwai'] = -1
    else:
        f['F13_D_neiwai'] = 0

    # F14 D_zhongzheng 中正: 二五皆当位则中正(+1)，皆失位则不正(-1)
    er_ok = (lines6[1] == 0)  # 二爻宜阴
    wu_ok = (lines6[4] == 1)  # 五爻宜阳
    if er_ok and wu_ok:
        f['F14_D_zhongzheng'] = 1
    elif not er_ok and not wu_ok:
        f['F14_D_zhongzheng'] = -1
    else:
        f['F14_D_zhongzheng'] = 0

    return f


def calc_features_8d_hu(lines6):
    """
    第三层：互卦8维（中间过程）
    lines6: [初,二,三,四,五,上] 1=阳 0=阴
    互卦：二三四爻为下互，三四五爻为上互
    连续特征: [0,1] 或 [-1,+1]
    返回 dict F15-F22
    """
    assert len(lines6) == 6
    f = {}
    # 互卦取爻
    hu_lower = lines6[1:4]   # 二三四
    hu_upper = lines6[2:5]   # 三四五
    # 互卦三爻字符串（下到上）
    hu_lower_str = ''.join(map(str, hu_lower))
    hu_upper_str = ''.join(map(str, hu_upper))
    # 互卦对应的八卦
    hu_lower_tri = TRIGRAM_NAMES.get(tuple(hu_lower), '?')
    hu_upper_tri = TRIGRAM_NAMES.get(tuple(hu_upper), '?')

    # F15 互卦中心度: 三爻参与两互卦程度。中间两爻(三四)在双互卦中出现次数/4
    # 三四爻各出现2次（下互+上互），二三各1次，五上各1次
    center_score = (hu_lower[1] + hu_upper[0]) / 2  # 三四爻阴阳值均值 [0,1]
    f['F15_center'] = round(center_score, 3)

    # F16 互卦枢纽度: 三爻(枢纽)阴阳与四爻(枢纽)关系。三为下互之终，四为上互之始
    # 枢纽阴阳相异则变化(-1)，相同则稳定(+1)，连续化
    f['F16_pivot'] = round(-1.0 if hu_lower[2] != hu_upper[0] else 1.0, 3)

    # F17 下互卦德评分: 下互卦（二三四）阳爻占比 [-1,1]
    f['F17_hu_lower_score'] = round((sum(hu_lower) / 3) * 2 - 1, 3)

    # F18 上互卦德评分: 上互卦（三四五）阳爻占比 [-1,1]
    f['F18_hu_upper_score'] = round((sum(hu_upper) / 3) * 2 - 1, 3)

    # F19 互卦综合评分: 上下互卦均值 [-1,1]
    f['F19_hu_total'] = round((f['F17_hu_lower_score'] + f['F18_hu_upper_score']) / 2, 3)

    # F20 互卦加权平均值: 中爻权重更高 (二:1, 三:2, 四:2, 五:1)
    weights = [1, 2, 2, 1]  # 二三四五
    hu_all = hu_lower + [hu_upper[2]]  # 二三四五
    wsum = sum(w * v for w, v in zip(weights, hu_all))
    f['F20_hu_weighted'] = round(wsum / 6, 3)

    # F21 互卦阴阳比: 四爻互卦中阳爻比例 [0,1]
    f['F21_hu_yang_ratio'] = round(sum(hu_all) / 4, 3)

    # F22 互卦当位率: 互卦爻位（二三四五对应原卦位）当位比例 [0,1]
    # 二(阴位)三(阳位)四(阴位)五(阳位)
    pos_ok = [
        1 if (hu_all[0] == 0) else 0,  # 二宜阴
        1 if (hu_all[1] == 1) else 0,  # 三宜阳
        1 if (hu_all[2] == 0) else 0,  # 四宜阴
        1 if (hu_all[3] == 1) else 0,  # 五宜阳
    ]
    f['F22_hu_dangwei_rate'] = round(sum(pos_ok) / 4, 3)

    # 附注：互卦卦名
    f['hu_names'] = f"{hu_lower_tri}→{hu_upper_tri}"

    return f


def analyze_hexagram(upper=None, lower=None, gua_index=None, lines=None):
    """主入口：输入卦象 → 6维特征 + 周易原文解读"""
    l6 = _lines_from_input(upper, lower, gua_index, lines)

    # 确定卦序
    if gua_index is not None:
        idx = gua_index
    else:
        key = ''.join(map(str, l6))
        idx = INDEX_BY_TRIGRAM.get(key)

    feats = calc_features_6d(l6)
    feats_8d = calc_features_8d(l6)
    feats_hu = calc_features_8d_hu(l6)

    result = {
        'gua_index': idx,
        'lines': l6,
        'lines_str': ''.join(map(str, l6)),
        'features': {k: v for k, v in feats.items() if not k.startswith(('dangwei_', 'ying_', 'cheng_', 'bi_'))},
        'details': {k: v for k, v in feats.items() if k.startswith(('dangwei_', 'ying_', 'cheng_', 'bi_'))},
        'features_8d': feats_8d,
        'features_hu': feats_hu,
    }

    if idx is not None:
        u_name, l_name, full_name, gua_ci = HEXAGRAMS[idx]
        result['gua_name'] = full_name
        result['upper'] = u_name
        result['lower'] = l_name
        result['gua_ci'] = gua_ci
        yao = YAO_CI.get(idx, [''] * 6)
        result['yao_ci'] = yao
        # 综合解读：结合特征与原文
        result['interpretation'] = interpret(idx, l6, feats, full_name, gua_ci, yao)
    return result


def interpret(idx, l6, feats, full_name, gua_ci, yao):
    """结合周易原文的特征解读"""
    parts = []
    parts.append(f"【{full_name}】卦辞：{gua_ci}")

    # 当位解读
    dw = sum(feats['dangwei_detail'])
    parts.append(f"当位：{dw}/6爻得正" + ("（得正者多，根基稳固）" if dw >= 4 else "（失正者多，需防根基不稳）"))

    # 有应解读
    yings = feats['ying_detail']
    n_ying = sum(yings)
    parts.append(f"有应：{n_ying}/3对相应" + ("（内外呼应，事有助力）" if n_ying >= 2 else ("（仅" + str(n_ying) + "对相应，助力有限）" if n_ying == 1 else "（三对皆不应，孤立无援）")))

    # 得中
    if feats['dezhong_er'] and feats['dezhong_wu']:
        parts.append("得中：二五皆得中（下卦与上卦之正，最贵）")
    elif feats['dezhong_wu']:
        parts.append("得中：五爻得中（君位得中，尊贵）")
    elif feats['dezhong_er']:
        parts.append("得中：二爻得中（臣位得中）")
    else:
        parts.append("得中：二五皆失中")

    # 承乘
    if feats['F4_cheng']:
        parts.append("顺承：有阴承阳之象（顺）")
    else:
        parts.append("顺承：无承象")
    if feats['F5_cheng_gang']:
        parts.append("乘刚：有阴乘阳之象（逆，防凌越）")
    else:
        parts.append("乘刚：无乘象")

    # 亲比
    if feats['F6_bi']:
        parts.append("亲比：有亲比之爻（近邻可依）")
    else:
        parts.append("亲比：无亲比（孤爻）")

    # 关键爻解读：挑一个最特殊的爻（不当位或乘刚）附爻辞
    special = None
    for i in range(6):
        if feats['cheng_gang_detail'][i]:
            special = i
            break
    if special is None:
        for i in range(6):
            if not feats['dangwei_detail'][i]:
                special = i
                break
    if special is not None:
        pos_names = ['初', '二', '三', '四', '五', '上']
        yin_yang = '阳' if l6[special] == 1 else '阴'
        parts.append(f"关键爻：{pos_names[special]}爻（{yin_yang}）——『{yao[special]}』")

    return '\n'.join(parts)


# ============ 命令行 ============
if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 3:
        r = analyze_hexagram(upper=sys.argv[1], lower=sys.argv[2])
    elif len(sys.argv) == 2:
        arg = sys.argv[1]
        if arg.isdigit():
            r = analyze_hexagram(gua_index=int(arg))
        elif len(arg) == 6 and set(arg) <= {'0', '1'}:
            r = analyze_hexagram(lines=arg)
        else:
            print("用法: python hexagram_features.py <上卦> <下卦> | <卦序1-64> | <6位二进制>")
            sys.exit(1)
    else:
        # 默认演示：乾卦
        r = analyze_hexagram(gua_index=1)

    print(f"卦象: {r.get('gua_name', '?')} ({r.get('lines_str', '')})")
    if 'gua_ci' in r:
        print(f"卦辞: {r['gua_ci']}")
    print("\n--- 第一层：基础6维 ---")
    for k, v in r['features'].items():
        print(f"  {k}: {v}")
    print("\n--- 第二层：卦德8维 ---")
    for k, v in r.get('features_8d', {}).items():
        print(f"  {k}: {v}")
    print("\n--- 第三层：互卦8维 ---")
    for k, v in r.get('features_hu', {}).items():
        print(f"  {k}: {v}")
    print("\n--- 细节 ---")
    for k, v in r['details'].items():
        print(f"  {k}: {v}")
    print("\n--- 周易原文解读 ---")
    print(r.get('interpretation', ''))
