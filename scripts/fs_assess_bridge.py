#!/usr/bin/env python3
"""
风水评估桥接脚本 — 微信@风水评估路由的CLI入口

被 wechat_prefix_router.py 或 agent 直接调用。
流程: 收图 → 通义千问VL识别 → DeepSeek+知识库分析 → 文本报告

用法:
  python fs_assess_bridge.py <图片路径>
  python fs_assess_bridge.py <图片路径> --room 客厅
  python fs_assess_bridge.py <图片路径> --room 卧室 --dir 坐北朝南
  python fs_assess_bridge.py --test       # 测试模式

返回: 格式化后的风水评估文本报告（可直接回复微信）
"""

import sys
import os
import re

# 加载 wechat_fs_assess.py 的核心逻辑
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

def load_assess_module():
    """加载 wechat_fs_assess.py 模块，使用 exec 避免 __main__ 干扰"""
    import types
    mod = types.ModuleType("wechat_fs_assess")
    mod.__file__ = os.path.join(SCRIPT_DIR, "wechat_fs_assess.py")
    
    # 保存原始 sys.argv 并清理，避免 main() 被触发
    old_argv = sys.argv
    sys.argv = ["wechat_fs_assess.py"]
    
    with open(mod.__file__, encoding="utf-8") as f:
        code = compile(f.read(), mod.__file__, "exec")
        exec(code, mod.__dict__)
    
    sys.argv = old_argv
    return mod


def process_wechat_image(img_path, room_type="客厅", direction=""):
    """
    程序化入口：分析一张风水照片，返回文本报告。
    
    参数:
        img_path: 图片文件路径
        room_type: 空间类型（客厅/卧室/厨房/办公室/店铺）
        direction: 朝向描述（可选）
    
    返回:
        str: 格式化后的风水评估报告（可直接回复微信）
    """
    if not os.path.exists(img_path):
        return f"❌ 图片不存在: {img_path}\n请重新发送照片。"
    
    try:
        mod = load_assess_module()
        
        # 1. 视觉识别
        vision_result = mod.vision_analyze(img_path, room_type)
        if "raw" in vision_result:
            return f"⚠️ 视觉分析未返回结构化结果，请重试或换一张照片。"
        
        # 2. 知识库检索
        kb_hits = mod.kb_retrieve(vision_result)
        
        # 3. DeepSeek 分析
        report = mod.deepseek_analyze(vision_result, kb_hits, direction)
        
        # 4. 格式化回复
        reply = mod.format_wechat_reply(report, vision_result)
        return reply
    
    except ImportError as e:
        return f"❌ 加载分析模块失败: {e}\n请检查 wechat_fs_assess.py 是否存在。"
    except Exception as e:
        return f"❌ 分析过程出错: {e}\n请稍后重试。"


def main():
    """CLI入口"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    if sys.argv[1] == "--test":
        run_self_test()
        return
    
    # 解析参数
    img_path = None
    room_type = "客厅"
    direction = ""
    
    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--room" and i + 1 < len(sys.argv):
            room_type = sys.argv[i + 1]
            i += 2
        elif arg == "--dir" and i + 1 < len(sys.argv):
            direction = sys.argv[i + 1]
            i += 2
        elif arg.startswith("--"):
            print(f"未知参数: {arg}", file=sys.stderr)
            i += 1
        else:
            img_path = arg
            i += 1
    
    if not img_path:
        print("❌ 请提供图片路径", file=sys.stderr)
        sys.exit(1)
    
    # 执行分析
    result = process_wechat_image(img_path, room_type, direction)
    print(result)


def run_self_test():
    """快速自检：验证模块加载"""
    print("🔍 fs_assess_bridge 自检中...\n")
    
    # 检查依赖脚本
    assess_path = os.path.join(SCRIPT_DIR, "wechat_fs_assess.py")
    if os.path.exists(assess_path):
        print(f"✅ wechat_fs_assess.py 存在 ({os.path.getsize(assess_path)} bytes)")
    else:
        print(f"❌ wechat_fs_assess.py 缺失")
        return
    
    # 检查知识库目录
    kb_path = "E:/课程/国学风水知识库"
    if os.path.isdir(kb_path):
        files = [f for f in os.listdir(kb_path) if f.endswith(".md")]
        print(f"✅ 风水知识库存在 ({len(files)} 个MD文件)")
    else:
        print(f"⚠️ 知识库目录不存在: {kb_path}")
    
    # 尝试加载模块
    try:
        mod = load_assess_module()
        print(f"✅ 模块加载成功")
        print(f"   函数: vision_analyze, kb_retrieve, deepseek_analyze, format_wechat_reply")
    except Exception as e:
        print(f"❌ 模块加载失败: {e}")
    
    # API 密钥检查（是否已配置）
    try:
        mod = load_assess_module()
        vision_key_preview = mod.VISION_KEY[:12] + "..." + mod.VISION_KEY[-4:]
        deepseek_key_preview = mod.DEEPSEEK_KEY[:12] + "..." + mod.DEEPSEEK_KEY[-4:]
        print(f"✅ 视觉API Key: {vision_key_preview}")
        print(f"✅ DeepSeek Key: {deepseek_key_preview}")
    except:
        print("⚠️ 无法读取API Key配置")
    
    print("\n✅ 自检完成")
    print("\n用法示例:")
    print("  python fs_assess_bridge.py /path/to/photo.jpg")
    print("  python fs_assess_bridge.py /path/to/photo.jpg --room 卧室 --dir 坐北朝南")


if __name__ == "__main__":
    main()
