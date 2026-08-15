#!/usr/bin/env python3
"""
风水课程 .txt 清洗脚本
- 移除时间戳 [00:20] [01:00] 等
- 移除 ``` 代码块标记
- 移除重复水印广告（公众号 益风说、真风水·益风说、讲师 | 许联斌 等）
- 移除连续重复段落
- 合并去重后的有效内容

用法: python clean_fengshui_txt.py [目录路径]
"""

import os
import re
import sys
from pathlib import Path


# 水印/噪音行模式（匹配到则删除）
NOISE_PATTERNS = [
    r'^真风水·益风说$',
    r'^公众号\s+益风说',
    r'^公众号\s+益风说水口探秘',
    r'^益福堂.*?(收录|编校|编|校录)',
    r'^【许联斌私教课】',
    r'^【许联试私教课】',
    r'^讲师\s*\|\s*许联斌',
    r'^讲师：许联斌',
    r'^私教课的学员朋友们',
    r'^益福堂许明先生',
    r'^益福堂许明生',
    r'^益风说',
    r'^《撼龙经》$',
    r'^《疑龙经》$',
    r'^杨筠松著',
    r'^杨筠松原著',
    r'^形势、理气、做法、日课',
    r'^理论、实践、师承、天赋',
    r'^寻龙、识砂、辨水、点穴',
    r'^立向、做法、三元、总结答疑',
    r'^\[全文完\]',
    r'^\(全文完\)',
]

# 时间戳模式 [00:20] [01:00:15]
TIMESTAMP_RE = re.compile(r'^\[\d+:\d+(:\d+)?\]\s*')

# 代码块标记
CODE_FENCE_RE = re.compile(r'^```')


def is_noise_line(line: str) -> bool:
    """判断是否为噪音行"""
    stripped = line.strip()
    if not stripped:
        return False  # 保留空行（段落分隔）
    
    # 时间戳
    if TIMESTAMP_RE.match(stripped):
        return True
    
    # 代码块
    if CODE_FENCE_RE.match(stripped):
        return True
    
    # 水印文字
    for pattern in NOISE_PATTERNS:
        if re.match(pattern, stripped):
            return True
    
    return False


def clean_file(input_path: Path, output_path: Path) -> dict:
    """清洗单个文件"""
    with open(input_path, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    
    original_lines = len(lines)
    cleaned_lines = []
    
    for line in lines:
        if not is_noise_line(line):
            cleaned_lines.append(line)
    
    # 合并连续空行为最多1个空行
    merged = []
    prev_empty = False
    for line in cleaned_lines:
        is_empty = line.strip() == ''
        if is_empty and prev_empty:
            continue
        merged.append(line)
        prev_empty = is_empty
    
    cleaned_lines = merged
    
    # 去除开头的空行
    while cleaned_lines and cleaned_lines[0].strip() == '':
        cleaned_lines.pop(0)
    
    # 去除结尾的空行
    while cleaned_lines and cleaned_lines[-1].strip() == '':
        cleaned_lines.pop()
    
    # 写入
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.writelines(cleaned_lines)
    
    removed = original_lines - len(cleaned_lines)
    return {
        'original': original_lines,
        'cleaned': len(cleaned_lines),
        'removed': removed,
    }


def process_directory(input_dir: Path, output_dir: Path):
    """递归处理目录下所有 .txt 文件"""
    txt_files = sorted(input_dir.rglob('*.txt'))
    total_stats = {'original': 0, 'cleaned': 0, 'removed': 0}
    skipped = 0
    failed = []
    
    print(f"📁 目录: {input_dir}")
    print(f"📄 找到 {len(txt_files)} 个 .txt 文件")
    print()
    
    for i, txt_path in enumerate(txt_files, 1):
        # 保持相对路径结构
        rel_path = txt_path.relative_to(input_dir)
        out_path = output_dir / rel_path
        
        try:
            stats = clean_file(txt_path, out_path)
            total_stats['original'] += stats['original']
            total_stats['cleaned'] += stats['cleaned']
            total_stats['removed'] += stats['removed']
            
            if stats['removed'] > 0:
                print(f"  [{i}/{len(txt_files)}] {rel_path} → {stats['removed']}/{stats['original']} 行移除 ({stats['removed']/stats['original']*100:.0f}%)")
            else:
                skipped += 1
                
        except Exception as e:
            failed.append(str(rel_path))
            print(f"  ❌ [{i}/{len(txt_files)}] {rel_path} → 失败: {e}")
    
    # 报告
    print()
    print("=" * 50)
    print(f"📊 清洗统计")
    print(f"   总文件: {len(txt_files)}")
    print(f"   成功清洗: {len(txt_files) - len(failed)}")
    print(f"   无需清洗: {skipped}")
    print(f"   失败: {len(failed)}")
    print(f"   原始总行数: {total_stats['original']}")
    print(f"   清洗后行数: {total_stats['cleaned']}")
    print(f"   移除行数: {total_stats['removed']} ({total_stats['removed']/total_stats['original']*100:.0f}%)")
    
    if failed:
        print(f"\n❌ 失败文件:")
        for f in failed:
            print(f"   - {f}")
    
    return total_stats


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python clean_fengshui_txt.py <输入目录> [输出目录]")
        print("示例: python clean_fengshui_txt.py E:/课程/国学风水知识库/02_课程资料")
        sys.exit(1)
    
    input_dir = Path(sys.argv[1])
    if not input_dir.exists():
        print(f"❌ 目录不存在: {input_dir}")
        sys.exit(1)
    
    if len(sys.argv) >= 3:
        output_dir = Path(sys.argv[2])
    else:
        name = input_dir.name
        parent = input_dir.parent
        output_dir = parent / f"{name}_已清洗"
    
    process_directory(input_dir, output_dir)
    print(f"\n✅ 清洗完成！输出目录: {output_dir}")
