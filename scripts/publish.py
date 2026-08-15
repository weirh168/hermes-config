#!/usr/bin/env python3
"""
风水文章发布全链路：违禁词检查 → 修复 → MD转DOCX → WPS打开

用法:
  python publish.py 文章.md
  python publish.py 文章.md --skip-check     # 跳过违禁词检查
  python publish.py 文章.md --only-check      # 只检查不转换
"""
import sys, os, argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
CONTENT_CHECK = SCRIPT_DIR / "content_check.py"
MD2DOCX = SCRIPT_DIR / "md2docx.py"
IMG_DIRS = [
    "F:/风水/风水图片及视频",
    "E:/课程/国学风水知识库/图片及视频",
]

def run_check(md_path, fix=True):
    import subprocess
    args = [sys.executable, str(CONTENT_CHECK), str(md_path)]
    if fix:
        args.append("--fix")
    result = subprocess.run(args, capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0 and not fix:
        print(result.stderr)
    return result.returncode == 0

def run_convert(md_path, open_wps=True, output=None):
    import subprocess
    args = [
        sys.executable, str(MD2DOCX), str(md_path),
        "--img-dir", *IMG_DIRS,
    ]
    if output:
        args += ["-o", str(output)]
    if open_wps:
        args.append("--open")
    result = subprocess.run(args, capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
    return result.returncode == 0

def main():
    parser = argparse.ArgumentParser(description="风水文章发布全链路")
    parser.add_argument("input", help="Markdown文件")
    parser.add_argument("--skip-check", action="store_true", help="跳过违禁词检查")
    parser.add_argument("--only-check", action="store_true", help="只检查不转换")
    parser.add_argument("--no-open", action="store_true", help="不自动打开WPS")
    args = parser.parse_args()

    md_path = Path(args.input)
    if not md_path.exists():
        print(f"❌ 文件不存在: {args.input}")
        sys.exit(1)

    print("=" * 50)
    print(f"📋 发布: {md_path.name}")
    print("=" * 50)

    # Step 1: 违禁词检查
    if not args.skip_check:
        print("\n🔍 Step 1: 违禁词检查")
        print("-" * 30)
        ok = run_check(md_path, fix=not args.only_check)
        if not ok and args.only_check:
            print("\n⚠️  存在违禁内容，手动修改后重新发布")
            sys.exit(1)

    if args.only_check:
        return

    # Step 2: MD→DOCX → 输出到待发布文件夹
    print("\n📝 Step 2: 生成DOCX（图片嵌入）→ 待发布文件夹")
    print("-" * 30)
    # 输出到 E:\课程\待发布\
    publish_dir = Path("E:/课程/待发布")
    publish_dir.mkdir(parents=True, exist_ok=True)
    out_path = str(publish_dir / Path(md_path).with_suffix('.docx').name)
    run_convert(md_path, open_wps=not args.no_open, output=out_path)

    print("\n✅ 全链路完成")
    print(f"   Markdown: {md_path}")
    print(f"   DOCX:     {md_path.with_suffix('.docx')}")

if __name__ == "__main__":
    main()
