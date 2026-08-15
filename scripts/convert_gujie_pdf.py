# 古籍PDF批量转换脚本
# 使用anydoc将古籍PDF转换为Markdown

import subprocess
from pathlib import Path
import json
from datetime import datetime

# 配置
OUTPUT_DIR = Path("E:/知识库/markdown/古籍")
LOG_FILE = Path("E:/知识库/markdown/convert_log.json")

# 确保输出目录存在
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 搜索古籍PDF
def find_gujie_pdfs(search_dirs):
    """搜索古籍PDF文件"""
    pdf_files = []
    keywords = ['古籍', '经典', '命理', '八字', '风水', '周易', '论语', '道德经']
    
    for search_dir in search_dirs:
        search_path = Path(search_dir)
        if not search_path.exists():
            continue
        
        for pdf in search_path.rglob("*.pdf"):
            # 检查文件名是否包含古籍关键词
            name_lower = pdf.name.lower()
            if any(kw in name_lower for kw in keywords):
                pdf_files.append(pdf)
            elif 'classic' in name_lower or 'ancient' in name_lower or 'chinese' in name_lower:
                pdf_files.append(pdf)
    
    return pdf_files

# 转换单个文件
def convert_pdf(pdf_path):
    """使用anydoc转换PDF"""
    output_path = OUTPUT_DIR / f"{pdf_path.stem}.md"
    
    try:
        result = subprocess.run(
            ["anydoc", str(pdf_path), "-o", str(output_path)],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0 and output_path.exists():
            content = output_path.read_text(encoding='utf-8')
            return {
                "file": str(pdf_path),
                "output": str(output_path),
                "chars": len(content),
                "status": "success",
                "content": content[:500]  # 只保存前500字符用于预览
            }
        else:
            return {
                "file": str(pdf_path),
                "output": str(output_path),
                "status": "failed",
                "error": result.stderr
            }
    except subprocess.TimeoutExpired:
        return {
            "file": str(pdf_path),
            "status": "failed",
            "error": "Timeout"
        }
    except Exception as e:
        return {
            "file": str(pdf_path),
            "status": "failed",
            "error": str(e)
        }

# 主流程
def main():
    print("=" * 60)
    print("古籍PDF批量转换")
    print("=" * 60)
    
    # 搜索目录
    search_dirs = [
        "E:/知识库",
        "D:/MyWorkSpace",
        "C:/Users/P15/Documents",
        "C:/Users/P15/Desktop",
    ]
    
    print("\n1. 搜索古籍PDF...")
    pdf_files = find_gujie_pdfs(search_dirs)
    print(f"   找到 {len(pdf_files)} 个古籍PDF文件")
    
    if not pdf_files:
        print("   未找到古籍PDF，尝试搜索所有PDF...")
        # 尝试搜索所有PDF
        all_pdfs = []
        for search_dir in search_dirs:
            search_path = Path(search_dir)
            if search_path.exists():
                all_pdfs.extend(list(search_path.rglob("*.pdf")))
        pdf_files = all_pdfs[:20]  # 最多20个
        print(f"   找到 {len(pdf_files)} 个PDF文件")
    
    # 显示找到的文件
    print("\n2. 待转换文件:")
    for pdf in pdf_files:
        size = pdf.stat().st_size / 1024
        print(f"   - {pdf.name} ({size:.1f}KB)")
    
    # 转换
    print("\n3. 开始转换...")
    results = []
    for i, pdf in enumerate(pdf_files, 1):
        print(f"   [{i}/{len(pdf_files)}] 转换 {pdf.name}...")
        result = convert_pdf(pdf)
        results.append(result)
        
        if result["status"] == "success":
            print(f"      ✅ 成功 ({result['chars']} 字符)")
        else:
            print(f"      ❌ 失败: {result.get('error', 'Unknown')}")
    
    # 保存日志
    log_data = {
        "timestamp": datetime.now().isoformat(),
        "total": len(results),
        "success": len([r for r in results if r["status"] == "success"]),
        "failed": len([r for r in results if r["status"] == "failed"]),
        "results": results
    }
    
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)
    
    print("\n4. 转换完成!")
    print(f"   成功: {log_data['success']} 个")
    print(f"   失败: {log_data['failed']} 个")
    print(f"   日志: {LOG_FILE}")
    print(f"   输出目录: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()