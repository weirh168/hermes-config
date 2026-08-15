"""知识库语义搜索模块 — Hermes 可直接 import"""
import os, json, chromadb
from chromadb.config import Settings

CHROMA_DIR = os.path.expanduser("~/.hermes/kb-vector-index")

_client = None
_collection = None

def _get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(
            path=CHROMA_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        _collection = _client.get_collection("kb_all")
    return _collection

def search_kb(query: str, n_results: int = 5, domain: str = None) -> list[dict]:
    """
    语义搜索知识库
    
    参数:
        query: 自然语言查询
        n_results: 返回结果数
        domain: 领域过滤 ("风水"/"命理"/"酸菜"/None=全部)
    
    返回:
        [{file, title, content, distance}, ...]
    """
    coll = _get_collection()
    where = None
    if domain:
        where = {"file": {"$contains": domain}}
    
    results = coll.query(
        query_texts=[query],
        n_results=n_results,
        where=where,
    )
    
    output = []
    for i in range(len(results["ids"][0])):
        output.append({
            "file": results["metadatas"][0][i]["file"],
            "title": results["metadatas"][0][i]["title"],
            "content": results["documents"][0][i][:500],
            "distance": round(results["distances"][0][i], 4),
        })
    return output

def kb_stats() -> dict:
    """索引统计"""
    manifest_path = os.path.join(CHROMA_DIR, "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            return json.load(f)
    return {"error": "index not built"}
