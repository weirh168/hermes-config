#!/usr/bin/env python3
"""Memory-OS Layer 5: 记忆向量去重 + 相似度合并 (TF-IDF 实现)
替代 Qdrant 向量库，无需 Docker，纯本地运行。
用法: python3 memory-vector-dedup.py [--threshold 0.92]
配合 Cron 每周自动清理。
"""
import sqlite3, json, re, os, sys
from collections import Counter
from math import log, sqrt
from pathlib import Path

MEMORY_DB = Path.home() / ".hermes" / "memory.db"
THRESHOLD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.92

# ── TF-IDF 向量化 ──

def tokenize(text: str) -> list[str]:
    """中英文混合分词"""
    # 中文: 2-4字符词组
    cn = re.findall(r'[\u4e00-\u9fa5]{2,4}', text)
    # 英文: 小写单词
    en = re.findall(r'[a-zA-Z]{2,}', text.lower())
    return cn + en

def compute_idf(documents: list[str]) -> dict[str, float]:
    df = Counter()
    for doc in documents:
        df.update(set(tokenize(doc)))
    N = len(documents)
    return {term: log(N / (freq + 1)) + 1 for term, freq in df.items()}

def tfidf_vector(text: str, idf: dict[str, float]) -> dict[str, float]:
    tokens = tokenize(text)
    tf = Counter(tokens)
    max_tf = max(tf.values()) if tf else 1
    return {t: (f / max_tf) * idf.get(t, 0) for t, f in tf.items()}

def cosine_sim(v1: dict[str, float], v2: dict[str, float]) -> float:
    common = set(v1) & set(v2)
    if not common:
        return 0.0
    dot = sum(v1[t] * v2[t] for t in common)
    norm1 = sqrt(sum(v * v for v in v1.values()))
    norm2 = sqrt(sum(v * v for v in v2.values()))
    return dot / (norm1 * norm2) if norm1 and norm2 else 0.0

# ── 主流程 ──

def main():
    if not MEMORY_DB.exists():
        print("No memory.db found")
        return

    conn = sqlite3.connect(str(MEMORY_DB))
    cur = conn.execute("SELECT id, target, content FROM memory_entries")
    rows = cur.fetchall()

    if len(rows) < 2:
        print(f"Only {len(rows)} entries, nothing to dedup")
        conn.close()
        return

    # 分 target 计算 (不同 target 不合并)
    targets = {}
    for row_id, target, content in rows:
        targets.setdefault(target, []).append((row_id, content))

    merged = 0
    for target, entries in targets.items():
        docs = [e[1] for e in entries]
        idf = compute_idf(docs)
        vectors = [(e[0], tfidf_vector(e[1], idf)) for e in entries]

        # 找相似对
        to_merge = set()
        for i in range(len(vectors)):
            for j in range(i + 1, len(vectors)):
                sim = cosine_sim(vectors[i][1], vectors[j][1])
                if sim >= THRESHOLD:
                    # 保留较长的
                    id_a, id_b = vectors[i][0], vectors[j][0]
                    keep, drop = (id_a, id_b) if len(docs[i]) >= len(docs[j]) else (id_b, id_a)
                    to_merge.add(drop)
                    print(f"[{target}] SIM={sim:.3f} → merge id={drop} into id={keep}")
                    merged += 1

        for drop_id in to_merge:
            conn.execute("DELETE FROM memory_entries WHERE id=?", (drop_id,))

    conn.commit()
    conn.close()
    print(f"\nDone: merged {merged} entries (threshold={THRESHOLD})")

if __name__ == "__main__":
    main()
