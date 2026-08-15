#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
发送简历到微信
"""

import os
import json

def send_to_wechat(file_path):
    """发送文件到微信"""
    
    # 文件路径
    file_path = r'C:\Users\P15\AppData\Local\hermes\data\韦荣浩简历_优化版.docx'
    
    # 检查文件
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return False
    
    # 文件大小
    file_size = os.path.getsize(file_path)
    print(f"✅ 文件已生成: {file_path}")
    print(f"📊 文件大小: {file_size / 1024:.1f} KB")
    
    # 返回文件信息供Hermes发送
    result = {
        "file_path": file_path,
        "file_name": "韦荣浩简历_优化版.docx",
        "file_size": file_size,
        "status": "ready"
    }
    
    return result

if __name__ == '__main__':
    result = send_to_wechat(r'C:\Users\P15\AppData\Local\hermes\data\韦荣浩简历_优化版.docx')
    print(json.dumps(result, ensure_ascii=False, indent=2))