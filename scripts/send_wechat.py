#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通过微信发送文件
"""

import os
import sys

def send_via_wechat(file_path):
    """发送文件到微信"""
    # 检查文件是否存在
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return False
    
    # 获取文件大小
    file_size = os.path.getsize(file_path)
    print(f"📄 文件: {file_path}")
    print(f"📊 大小: {file_size / 1024:.1f} KB")
    
    # 返回文件路径，供Hermes发送
    print(f"\n✅ 文件已准备好，请手动发送到微信")
    print(f"📍 文件位置: {file_path}")
    print(f"📍 桌面位置: C:/Users/P15/Desktop/韦荣浩简历_优化版.docx")
    
    return True

if __name__ == '__main__':
    file_path = r'C:\Users\P15\AppData\Local\hermes\data\韦荣浩简历_优化版.docx'
    send_via_wechat(file_path)