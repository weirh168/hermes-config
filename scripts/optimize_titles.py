#!/usr/bin/env python3
"""优化头条标题至25字以内"""
from pathlib import Path
import re

OUTPUT_DIR = Path(r"C:/Users/P15/Desktop/浩说心语")

def optimize_title(title):
    """压缩标题至25字"""
    # 通用压缩规则
    rules = [
        (r"我被裁后把自己卖给了", "我卖身"),
        (r"从年薪\d+万到简历石沉大海", "从280万到失业"),
        (r"把命卖给了写作", "卖命写作"),
        (r"陪读\d+年孩子成绩倒数", "陪读多年成绩差"),
        (r"歇斯底里到接受平凡", "崩溃到和解"),
        (r"离家\d+公里", "离家远"),
        (r"父亲住院我却在送外卖", "父病送外卖"),
        (r"当了十年老好人", "十年老好人"),
        (r"不敢拒绝到学会说不", "学会拒绝"),
        (r"我还是我妈的提款机", "我是提款机"),
        (r"从扶妹魔到划清界限", "拒扶妹"),
        (r"辞职创业\d+个月", "创业失败"),
        (r"亏了\d+万", "亏钱"),
        (r"体检报告上写着", "体检发现"),
        (r"结节.*不敢看结果", "查出结节"),
        (r"不敢看结果到积极治疗", "确诊后行动"),
        (r"北漂\d+年搬了\d+次家", "北漂多次搬家"),
        (r"从出租屋到租不起", "租房难"),
        (r"结婚\d+年睡客房", "睡客房多年"),
        (r"冷战三年快离婚", "冷战将离"),
        (r"负债\d+万", "负债多"),
        (r"被催收逼到绝路", "催收逼债"),
        (r"从跳楼边缘到月入过万", "绝路到翻身"),
        (r"比.*更可怕的，是\d+岁才懂", "大龄才懂"),
        (r"比.*更可怕的，是\d+岁才看清", "晚悟"),
    ]
    
    for pattern, replacement in rules:
        title = re.sub(pattern, replacement, title)
    
    # 如果还是太长，截断
    if len(title) > 25:
        title = title[:22] + "…"
    
    return title

def main():
    print("=" * 60)
    print("优化标题至25字以内")
    print("=" * 60)
    
    count = 0
    files = list(OUTPUT_DIR.glob("头条_*_v*.md"))
    
    for f in files:
        content = f.read_text(encoding="utf-8")
        lines = content.split('\n')
        if not lines:
            continue
        
        original = lines[0]
        optimized = optimize_title(original)
        
        if optimized != original:
            lines[0] = optimized
            new_content = '\n'.join(lines)
            f.write_text(new_content, encoding="utf-8")
            print(f"\n✅ {f.name}")
            print(f"   原({len(original)}字): {original}")
            print(f"   新({len(optimized)}字): {optimized}")
            count += 1
    
    print(f"\n共优化 {count} 个标题")

if __name__ == "__main__":
    main()
