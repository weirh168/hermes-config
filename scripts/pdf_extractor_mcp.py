#!/usr/bin/env python3
"""
PDF Extractor MCP Server v2.0
智能分类 + 结构化提取 + 按需OCR
"""
import sys
import json
import base64
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Error: pymupdf not installed", file=sys.stderr)
    sys.exit(1)

class PDFType(Enum):
    """PDF类型"""
    ELECTRONIC = "electronic"      # 电子PDF，有真实文字
    SCANNED = "scanned"            # 扫描PDF，纯图片
    HYBRID = "hybrid"              # 混合PDF，部分电子部分扫描
    UNKNOWN = "unknown"            # 无法判断

class StructureType(Enum):
    """内容结构"""
    SINGLE_COLUMN = "single_column"
    DOUBLE_COLUMN = "double_column"
    TABLE_HEAVY = "table_heavy"
    MIXED = "mixed"

@dataclass
class PDFAnalysis:
    """PDF分析结果"""
    pdf_type: PDFType
    structure: StructureType
    total_pages: int
    electronic_pages: int
    scanned_pages: int
    has_tables: bool
    has_images: bool
    text_density: float  # 文字密度 0-1
    needs_ocr: bool

TOOL_SCHEMA = {
    "name": "analyze_pdf",
    "description": "智能分析PDF类型和结构，判断是否需要OCR",
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "PDF文件路径"}
        },
        "required": ["path"]
    }
}

TOOL_SCHEMA_EXTRACT = {
    "name": "extract_pdf",
    "description": "提取PDF文字，智能分类后按需处理",
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "PDF文件路径"},
            "pages": {"type": "array", "items": {"type": "integer"}, "description": "页码列表(1-indexed)，空表示全部"},
            "use_ocr": {"type": "boolean", "description": "强制使用OCR(默认智能判断)"},
            "output_format": {"type": "string", "enum": ["text", "markdown", "json"], "description": "输出格式"}
        },
        "required": ["path"]
    }
}

def analyze_pdf_page(page) -> Tuple[PDFType, Dict]:
    """分析单页PDF"""
    text = page.get_text("text")
    images = page.get_images()
    tables = page.find_tables()
    
    # 检测文字
    text_len = len(text.strip())
    has_text = text_len > 100  # 有实质文字内容
    
    # 检测图片
    has_images = len(images) > 0
    
    # 检测表格
    has_tables = len(tables.tables) > 0 if tables else False
    
    # 检测空白页
    is_blank = text_len < 10 and not has_images
    
    # 判断页面类型
    if is_blank:
        return PDFType.UNKNOWN, {"blank": True, "text_len": 0}
    
    if has_text and not has_images:
        # 有文字无图片，可能是电子PDF
        return PDFType.ELECTRONIC, {
            "text_len": text_len,
            "has_tables": has_tables,
            "has_images": False
        }
    
    if not has_text and has_images:
        # 无文字有大量图片，可能是扫描页
        return PDFType.SCANNED, {
            "text_len": 0,
            "image_count": len(images),
            "has_tables": False
        }
    
    if has_text and has_images:
        # 有文字也有图片，可能是混合内容
        if text_len < 50:
            return PDFType.HYBRID, {
                "text_len": text_len,
                "image_count": len(images),
                "mixed": True
            }
        return PDFType.ELECTRONIC, {
            "text_len": text_len,
            "has_tables": has_tables,
            "has_images": True
        }
    
    return PDFType.UNKNOWN, {
        "text_len": text_len,
        "has_images": has_images
    }

def detect_structure(doc) -> StructureType:
    """检测文档结构"""
    sample_pages = min(5, len(doc))
    double_column_count = 0
    table_count = 0
    
    for i in range(sample_pages):
        page = doc[i]
        text = page.get_text("text")
        
        # 检测双栏：检查文字中是否有明显的分栏特征
        lines = text.split('\n')
        if len(lines) > 10:
            # 检查是否有两列特征
            col_breaks = sum(1 for line in lines if len(line) > 50 and line[25:30].strip() != '')
            if col_breaks > len(lines) * 0.3:
                double_column_count += 1
        
        # 检测表格
        tables = page.find_tables()
        if tables and tables.tables:
            table_count += len(tables.tables)
    
    if table_count > sample_pages * 0.5:
        return StructureType.TABLE_HEAVY
    if double_column_count > sample_pages * 0.5:
        return StructureType.DOUBLE_COLUMN
    if table_count > 0 or double_column_count > 0:
        return StructureType.MIXED
    return StructureType.SINGLE_COLUMN

def analyze_pdf(path: str) -> PDFAnalysis:
    """分析PDF"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    
    doc = fitz.open(str(path))
    
    total_pages = len(doc)
    electronic_pages = 0
    scanned_pages = 0
    hybrid_pages = 0
    
    for page_num in range(total_pages):
        page = doc[page_num]
        pdf_type, info = analyze_pdf_page(page)
        
        if pdf_type == PDFType.ELECTRONIC:
            electronic_pages += 1
        elif pdf_type == PDFType.SCANNED:
            scanned_pages += 1
        elif pdf_type == PDFType.HYBRID:
            hybrid_pages += 1
    
    # 判断整体类型
    if electronic_pages == total_pages:
        pdf_type = PDFType.ELECTRONIC
    elif scanned_pages == total_pages:
        pdf_type = PDFType.SCANNED
    elif electronic_pages > scanned_pages and electronic_pages > hybrid_pages:
        pdf_type = PDFType.ELECTRONIC
    elif scanned_pages > electronic_pages and scanned_pages > hybrid_pages:
        pdf_type = PDFType.SCANNED
    else:
        pdf_type = PDFType.HYBRID
    
    # 检测结构
    structure = detect_structure(doc)
    
    # 检测表格
    has_tables = any(doc[i].find_tables().tables if i < len(doc) else False for i in range(min(5, total_pages)))
    
    # 检测图片
    has_images = sum(len(doc[i].get_images()) for i in range(min(5, total_pages))) > 0
    
    # 计算文字密度
    total_text_len = sum(len(doc[i].get_text("text")) for i in range(min(10, total_pages)))
    text_density = total_text_len / (total_pages * 2000) if total_pages > 0 else 0  # 假设每页最多2000字符
    
    # 判断是否需要OCR
    needs_ocr = (pdf_type == PDFType.SCANNED) or (pdf_type == PDFType.HYBRID and scanned_pages > 0)
    
    doc.close()
    
    return PDFAnalysis(
        pdf_type=pdf_type,
        structure=structure,
        total_pages=total_pages,
        electronic_pages=electronic_pages,
        scanned_pages=scanned_pages,
        has_tables=has_tables,
        has_images=has_images,
        text_density=min(text_density, 1.0),
        needs_ocr=needs_ocr
    )

def extract_text_smart(doc, page, use_ocr: bool = False) -> str:
    """智能提取文字"""
    # 先尝试直接提取
    text = page.get_text("text")
    
    # 检查是否需要OCR
    if len(text.strip()) < 50 and use_ocr:
        # 使用OCR提取
        try:
            pix = page.get_pixmap(dpi=300)
            img_data = pix.tobytes("png")
            # 这里可以调用OCR服务
            # 暂时返回空，实际需要接入OCR
            return ""
        except:
            pass
    
    return text

def extract_pdf(path: str, pages: Optional[List[int]] = None, use_ocr: bool = False, 
                output_format: str = "text") -> Dict:
    """提取PDF"""
    path = Path(path)
    if not path.exists():
        return {"error": f"File not found: {path}"}
    
    try:
        doc = fitz.open(str(path))
        analysis = analyze_pdf(str(path))
        
        result = {
            "path": str(path),
            "analysis": {
                "pdf_type": analysis.pdf_type.value,
                "structure": analysis.structure.value,
                "total_pages": analysis.total_pages,
                "electronic_pages": analysis.electronic_pages,
                "scanned_pages": analysis.scanned_pages,
                "needs_ocr": analysis.needs_ocr,
                "text_density": round(analysis.text_density, 2)
            },
            "pages": []
        }
        
        # 提取内容
        if pages:
            page_range = [p - 1 for p in pages if 1 <= p <= len(doc)]
        else:
            page_range = list(range(len(doc)))
        
        for page_num in page_range:
            page = doc[page_num]
            text = extract_text_smart(doc, page, use_ocr or analysis.needs_ocr)
            
            result["pages"].append({
                "page": page_num + 1,
                "text": text,
                "type": "electronic" if page_num < analysis.electronic_pages else "scanned"
            })
        
        doc.close()
        return result
        
    except Exception as e:
        return {"error": str(e)}

def main():
    """MCP协议主循环"""
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            
            try:
                msg = json.loads(line)
            except:
                continue
            
            if msg.get("method") == "initialize":
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg["id"],
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "pdf-extractor-v2", "version": "2.0.0"}
                    }
                }
                print(json.dumps(resp))
            
            elif msg.get("method") == "tools/list":
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg["id"],
                    "result": {"tools": [TOOL_SCHEMA, TOOL_SCHEMA_EXTRACT]}
                }
                print(json.dumps(resp))
            
            elif msg.get("method") == "tools/call":
                params = msg.get("params", {})
                tool_name = params.get("name", "")
                
                if tool_name == "analyze_pdf":
                    result = analyze_pdf(params.get("arguments", {}).get("path", ""))
                    resp = {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "result": {"content": [{"type": "text", "text": json.dumps({
                            "pdf_type": result.pdf_type.value,
                            "structure": result.structure.value,
                            "total_pages": result.total_pages,
                            "electronic_pages": result.electronic_pages,
                            "scanned_pages": result.scanned_pages,
                            "needs_ocr": result.needs_ocr,
                            "text_density": round(result.text_density, 2)
                        }, ensure_ascii=False)}]}
                    }
                    print(json.dumps(resp))
                
                elif tool_name == "extract_pdf":
                    args = params.get("arguments", {})
                    result = extract_pdf(
                        args.get("path", ""),
                        args.get("pages"),
                        args.get("use_ocr", False),
                        args.get("output_format", "text")
                    )
                    resp = {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}
                    }
                    print(json.dumps(resp))
        
        except Exception as e:
            print(f'{{"error": "{str(e)}"}}', file=sys.stderr)

if __name__ == "__main__":
    main()
