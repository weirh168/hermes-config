#!/usr/bin/env python3
"""
命理分析汇总查询工具
用法：
  python query_mingli_summary.py                 # 列出所有命例
  python query_mingli_summary.py 韦荣浩          # 查指定命例
  python query_mingli_summary.py --predictions   # 只看预测记录
  python query_mingli_summary.py --status        # 系统状态
"""
import json, sys, os

DB_PATH = "E:/课程/命理知识库/命理分析汇总.json"

def load():
    with open(DB_PATH, encoding="utf-8") as f:
        return json.load(f)

def list_all():
    db = load()
    print(f"📋 命理分析汇总 · 共 {len(db['命例列表'])} 人\n")
    for p in db["命例列表"]:
        has_data = "✅" if p["现有分析"] else "❌"
        bazi = f" | 八字: {p.get('八字', '无')}" if "八字" in p else ""
        print(f"  {has_data} {p['姓名']}{bazi}")
        for a in p["现有分析"]:
            print(f"     ├─ {a['类型']} ({a['日期']})")
        if not p["现有分析"]:
            print(f"     └─ ⚠️ {p.get('备注', '无数据')}")
    print(f"\n系统状态: {db['系统状态']['排盘引擎']}")

def query(name):
    db = load()
    for p in db["命例列表"]:
        if name in p["姓名"]:
            print(f"{'='*60}")
            print(f"姓名: {p['姓名']}")
            if "八字" in p:
                print(f"八字: {p['八字']}  |  日主: {p['日主']}  |  格局: {p['格局']}")
            if "出生" in p:
                print(f"出生: {p['出生']}")
            if "大运" in p:
                print(f"大运: {p['大运']}")
            print("")
            if p["现有分析"]:
                for a in p["现有分析"]:
                    print(f"┌─ {a['类型']} ({a['日期']} | {a.get('来源','')})")
                    if "文件路径" in a:
                        print(f"│  📄 {a['文件路径']}")
                    print(f"│")
                    # 按行分段显示摘要
                    summary = a["内容摘要"]
                    while len(summary) > 80:
                        idx = summary.rfind("。", 0, 81)
                        if idx < 0:
                            idx = 80
                        print(f"│  {summary[:idx+1]}")
                        summary = summary[idx+1:]
                    if summary:
                        print(f"│  {summary}")
                    print(f"└─")
            if "预测记录" in p and p["预测记录"]:
                print(f"┌─ 预测记录")
                for pred in p["预测记录"]:
                    print(f"│  {pred['年份']}年: {pred['事件']} (信度:{pred['信度']})")
                print(f"└─")
            if "备注" in p:
                print(f"⚠️ 备注: {p['备注']}")
            return
    print(f"❌ 未找到 '{name}'")

def show_predictions():
    db = load()
    print("📊 所有预测记录\n")
    for p in db["命例列表"]:
        if "预测记录" in p and p["预测记录"]:
            print(f"【{p['姓名']}】{p.get('八字','')}")
            for pred in p["预测记录"]:
                print(f"  {pred['年份']}年: {pred['事件']} (信度:{pred['信度']})")
            print()

def show_status():
    db = load()
    print("🔧 系统状态")
    for k, v in db["系统状态"].items():
        print(f"  {k}: {v}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        list_all()
    elif sys.argv[1] in ("--predictions", "-p"):
        show_predictions()
    elif sys.argv[1] in ("--status", "-s"):
        show_status()
    else:
        query(sys.argv[1])
