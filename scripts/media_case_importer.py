#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MediaCrawler 数据导入脚本
将采集的笔记/视频数据导入案例库
"""

import json
import re
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional


class MediaCaseImporter:
    """媒体平台案例导入器"""
    
    def __init__(self, case_library_path: str):
        self.library_path = Path(case_library_path)
        self.library_data = self._load_library()
    
    def _load_library(self) -> Dict:
        """加载案例库"""
        if self.library_path.exists():
            with open(self.library_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'version': '3.0',
            'generated_at': datetime.now().isoformat(),
            'total_cases': 0,
            'source': 'E盘知识库 + 网络采集',
            'cases': []
        }
    
    def _save_library(self):
        """保存案例库"""
        self.library_data['generated_at'] = datetime.now().isoformat()
        self.library_data['total_cases'] = len(self.library_data['cases'])
        
        with open(self.library_path, 'w', encoding='utf-8') as f:
            json.dump(self.library_data, f, ensure_ascii=False, indent=2)
    
    def import_xhs_notes(self, notes_dir: str) -> int:
        """导入小红书笔记数据"""
        imported = 0
        notes_path = Path(notes_dir)
        
        for json_file in notes_path.glob('**/*.json'):
            if 'note' in json_file.name.lower():
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    if isinstance(data, dict):
                        items = data.get('items', [])
                    elif isinstance(data, list):
                        items = data
                    else:
                        continue
                    
                    for item in items:
                        note_card = item.get('note_card', {})
                        title = note_card.get('display_title', '')
                        content = note_card.get('desc', '')
                        
                        if title and len(title) > 10:
                            case = {
                                'source': '小红书',
                                'title': title,
                                'content': content,
                                'url': f"https://www.xiaohongshu.com/explore/{item.get('id', '')}",
                                'collected_at': datetime.now().isoformat(),
                                'type': 'note'
                            }
                            self.library_data['cases'].append(case)
                            imported += 1
                    
                    print(f"导入 {json_file.name}: {imported} 条")
                    
                except Exception as e:
                    print(f"导入失败 {json_file.name}: {e}")
        
        return imported
    
    def import_bili_videos(self, videos_dir: str) -> int:
        """导入B站视频数据"""
        imported = 0
        videos_path = Path(videos_dir)
        
        for json_file in videos_path.glob('**/*.json'):
            if 'video' in json_file.name.lower():
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    if isinstance(data, dict):
                        items = data.get('result', [])
                    elif isinstance(data, list):
                        items = data
                    else:
                        continue
                    
                    for item in items:
                        title = item.get('title', '')
                        desc = item.get('desc', '')
                        
                        if title and len(title) > 10:
                            case = {
                                'source': 'B站',
                                'title': title,
                                'content': desc,
                                'url': f"https://www.bilibili.com/video/{item.get('bvid', '')}",
                                'collected_at': datetime.now().isoformat(),
                                'type': 'video'
                            }
                            self.library_data['cases'].append(case)
                            imported += 1
                    
                    print(f"导入 {json_file.name}: {imported} 条")
                    
                except Exception as e:
                    print(f"导入失败 {json_file.name}: {e}")
        
        return imported
    
    def import_all(self):
        """导入所有媒体数据"""
        media_dir = Path("C:/Users/P15/AppData/Local/hermes/tools/MediaCrawler/store")
        
        print("\n=== 开始导入媒体数据 ===\n")
        
        # 小红书
        xhs_dir = media_dir / 'xhs'
        if xhs_dir.exists():
            print(f"\n📱 小红书数据目录: {xhs_dir}")
            xhs_imported = self.import_xhs_notes(str(xhs_dir))
            print(f"✅ 小红书导入完成: {xhs_imported} 条\n")
        
        # B站
        bili_dir = media_dir / 'bilibili'
        if bili_dir.exists():
            print(f"\n📺 B站数据目录: {bili_dir}")
            bili_imported = self.import_bili_videos(str(bili_dir))
            print(f"✅ B站导入完成: {bili_imported} 条\n")
        
        # 保存
        self._save_library()
        print(f"\n📊 案例库总计: {len(self.library_data['cases'])} 条")
        
        return self.library_data['total_cases']


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    
    importer = MediaCaseImporter(
        "C:/Users/P15/AppData/Local/hermes/profiles/weixin-bazi/scripts/mingli_private_tutor/data/case_master_unified.json"
    )
    
    total = importer.import_all()
    print(f"\n✅ 导入完成！总案例数: {total}")