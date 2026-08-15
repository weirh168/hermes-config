#!/usr/bin/env python3
"""违禁词检查与替换工具（风水/命理通用）
用法:
  python3 content_check.py 文章.md                # 修复生成_safe.md
  python3 content_check.py 文章.md --fix           # 直接覆盖原文
  python3 content_check.py 文章.md --report        # 只报告不修改
"""
import sys, re, os
from pathlib import Path

# ===== 通用违禁词 =====
FORBIDDEN_GENERAL = {
    "最好的": "优秀的",
    "最好用的": "好用的",
    "全网第一": "广受认可",
    "全国第一": "知名",
    "第一品牌": "知名品牌",
    "独一无二": "独具特色",
    "顶级": "高级",
    "顶尖": "一流",
    "极品": "上等",
    "首选": "推荐",
    "唯一": "少有",
    "独家": "特有",
    "万能": "实用",
    "100%": "绝大多数",
    "百分百": "绝大多数",
    "永久": "长期",
    "永不": "不会",
    "彻底解决": "有效处理",
    "从根本上": "从源头上",
    "立竿见影": "逐步见效",
    "药到病除": "有效改善",
    "绝对": "相当",
    "肯定": "往往",
    "必定": "通常会",
    "必然": "大概率",
    "众所周知": "",
    "小编": "",
    "家人们": "",
    "赋能": "",
    "抓手": "",
    "闭环": "",
}

# ===== 风水专有违禁词 =====
FORBIDDEN_FENGSHUI = {
    "保证转运": "有助于调整气场",
    "改运": "改善运势",
    "保证发财": "有助于财气聚集",
    "作法": "布局调整",
    "施法": "调整",
    "开光": "净化",
    "符咒": "吉祥物",
    "灵符": "吉祥物",
    "招鬼": "化煞",
    "驱鬼": "化煞",
    "捉鬼": "化煞",
    "神仙保佑": "传统智慧认为",
    "显灵": "应验",
    "天机": "规律",
    "泄露天机": "揭示规律",
    "逆天改命": "改善运势",
    "改变命运": "改善运势",
    "治病": "调理",
    "治愈": "好转",
    "根治": "调理",
    "疗效": "作用",
    "稳赚": "稳健",
    "保本": "低风险",
    "零风险": "低风险",
    "无风险": "低风险",
    "躺着赚钱": "获得收益",
    "一夜暴富": "积累财富",
    "震惊": "值得关注",
    "删前速看": "速看",
    "出大事了": "需要注意",
}

# ===== 命理专有违禁词 =====
FORBIDDEN_MINGLI = {
    "算命": "命理分析",
    "算卦": "卦象解读",
    "预测": "趋势推演",
    "占卜": "易理推演",
    "算八字": "排盘解读",
    "算姻缘": "婚恋分析",
    "算财运": "财运推演",
    "改运": "运势调理",
    "逆天改命": "改善运势",
    "保证转运": "调理运势",
    "包发财": "有助财气",
}


def load_forbidden_words():
    """合并所有禁词表，长词优先"""
    merged = {}
    merged.update(FORBIDDEN_GENERAL)
    merged.update(FORBIDDEN_FENGSHUI)
    merged.update(FORBIDDEN_MINGLI)
    # 按长度降序排序（长词优先匹配）
    sorted_items = sorted(merged.items(), key=lambda x: -len(x[0]))
    return sorted_items


def check_file(md_path, mode="fix"):
    """检查并替换违禁词
    mode: "fix" 直接覆盖原文
          "report" 只报告不修改
          其他 生成_safe.md
    返回: (found_count, changes_list)
    """
    path = Path(md_path)
    if not path.exists():
        print(f"❌ 文件不存在: {md_path}")
        return 0, []

    text = path.read_text(encoding="utf-8")
    forbidden_words = load_forbidden_words()

    changes = []
    for word, replacement in forbidden_words:
        if not word:
            continue
        count = text.count(word)
        if count > 0:
            if not replacement:
                # 替换为空的词（如"众所周知"）→ 直接删除
                changes.append((word, "(删除)", count))
                if mode != "report":
                    text = text.replace(word, "")
            else:
                changes.append((word, replacement, count))
                if mode != "report":
                    text = text.replace(word, replacement)

    # 输出报告
    if changes:
        print(f"📋 违禁词报告 ({len(changes)} 处):")
        for word, rep, cnt in changes:
            print(f"   ❌ {word} → {rep} ({cnt}次)")
    else:
        print("✅ 无违禁词")

    # 写入
    if mode == "fix" and changes:
        path.write_text(text, encoding="utf-8")
        print(f"✅ 已修复原文: {md_path}")
    elif mode != "report" and changes:
        safe_path = path.with_name(path.stem + "_safe.md")
        safe_path.write_text(text, encoding="utf-8")
        print(f"✅ 已生成安全版: {safe_path}")
    elif mode == "report":
        pass

    return len(changes), changes


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    md_path = sys.argv[1]
    mode = "fix" if "--fix" in sys.argv else "report" if "--report" in sys.argv else "safe"

    found, _ = check_file(md_path, mode=mode)
    sys.exit(1 if found > 0 else 0)


if __name__ == "__main__":
    main()
