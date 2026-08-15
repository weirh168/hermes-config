#!/usr/bin/env python3
"""知识库向量索引构建器 — Markdown → ChromaDB"""
import os, json, hashlib, glob, re, time
from pathlib import Path

CHROMA_DIR = os.path.expanduser("~/.hermes/kb-vector-index")
KB_ROOTS = [
    "E:/课程/知识库",
    "E:/课程/国学风水知识库",
    "E:/课程/命理知识库",
    "E:/课程/AI知识库",
    "E:/课程/分析知识库",
]

def extract_chunks(md_path):
    """从 Markdown 提取可索引的文本块"""
    with open(md_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    # 按标题分块
    chunks = []
    lines = text.split("\n")
    current_title = "无标题"
    current_lines = []
    for line in lines:
        if line.startswith("#") and line.strip().startswith("#"):
            if current_lines:
                body = "\n".join(current_lines).strip()
                if len(body) > 50:
                    chunks.append({"title": current_title, "content": body})
            current_title = line.lstrip("#").strip()
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines:
        body = "\n".join(current_lines).strip()
        if len(body) > 50:
            chunks.append({"title": current_title, "content": body})
    return chunks

def index_kb():
    """扫描知识库，构建索引"""
    import chromadb
    from chromadb.config import Settings

    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR, settings=Settings(anonymized_telemetry=False))
    
    # 用 collection 名字区分知识库领域
    try:
        client.delete_collection("kb_all")
    except:
        pass
    collection = client.create_collection(
        name="kb_all",
        metadata={"hnsw:space": "cosine"}
    )

    files = []
    for root in KB_ROOTS:
        if os.path.isdir(root):
            for ext in ["*.md", "*.txt", "*.json"]:
                files.extend(glob.glob(os.path.join(root, "**", ext), recursive=True))
    
    print(f"扫描到 {len(files)} 个文件")
    
    ids, texts, metas = [], [], []
    skipped = 0
    for fpath in sorted(files):
        rel = os.path.relpath(fpath, "E:/课程")
        chunks = extract_chunks(fpath)
        for i, chunk in enumerate(chunks):
            chunk_id = hashlib.md5(f"{fpath}:{i}:{chunk['title']}".encode()).hexdigest()[:16]
            text = f"# {chunk['title']}\n\n{chunk['content']}"
            if len(text) < 20:
                skipped += 1
                continue
            ids.append(chunk_id)
            texts.append(text)
            metas.append({
                "file": rel,
                "title": chunk["title"],
                "path": fpath,
            })
        
        # 每 50 个文件进度
        if len(files) <= 100 or len(ids) % 500 == 0:
            print(f"  已处理 {len(ids)} 个文本块...")
    
    print(f"\n共提取 {len(ids)} 个文本块 (跳过 {skipped} 个过短)")
    
    # 分批添加（ChromaDB 单批上限）
    BATCH = 100
    for i in range(0, len(ids), BATCH):
        end = min(i + BATCH, len(ids))
        collection.add(
            ids=ids[i:end],
            documents=texts[i:end],
            metadatas=metas[i:end],
        )
        print(f"  写入索引 {end}/{len(ids)}")
    
    # 保存文件清单供增量更新
    manifest = {
        "indexed_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "file_count": len(files),
        "chunk_count": len(ids),
        "roots": KB_ROOTS,
    }
    with open(os.path.join(CHROMA_DIR, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ 索引完成: {len(ids)} 块, {len(files)} 文件")
    print(f"   位置: {CHROMA_DIR}")
    return manifest

if __name__ == "__main__":
    index_kb()
