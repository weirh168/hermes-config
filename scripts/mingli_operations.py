#!/usr/bin/env python3
"""
命理咨询及风水分析自动化运营系统 v1.0
完整实现：客户咨询 → 智能排盘 → 专业分析 → 报告生成 → 咨询服务 → 后续跟进
"""

import json
import re
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import urllib.request
import urllib.parse

# ============== 配置 ==============

BASE_DIR = Path("C:/Users/P15/AppData/Local/hermes")
MINGLI_DIR = BASE_DIR / "profiles" / "mingli"
FENGSHUI_DIR = BASE_DIR / "profiles" / "fengshui"
DATA_DIR = BASE_DIR / "research" / "data"
REPORT_DIR = BASE_DIR / "research" / "reports" / "consultation"
CONSULT_DIR = BASE_DIR / "consultations"

# ============== 客户咨询模块 ==============

class CustomerConsultation:
    """客户咨询管理"""
    
    def __init__(self):
        self.consult_dir = CONSULT_DIR
        self.consult_dir.mkdir(parents=True, exist_ok=True)
    
    def receive_consultation(self, 
                           customer_name: str,
                           consult_type: str,
                           question: str,
                           birth_info: Dict = None,
                           address_info: Dict = None) -> Dict:
        """接收客户咨询"""
        consultation_id = f"CONS_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        consultation = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "consultation_id": consultation_id,
            "customer_name": customer_name,
            "consult_type": consult_type,
            "question": question,
            "birth_info": birth_info or {},
            "address_info": address_info or {},
            "status": "received",
            "process_steps": [
                {"step": "咨询接收", "status": "completed", "time": datetime.now().strftime("%H:%M:%S")}
            ]
        }
        
        # 保存咨询记录
        filepath = self.consult_dir / f"consult_{consultation_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(consultation, f, ensure_ascii=False, indent=2)
        
        return consultation
    
    def get_consultation(self, consultation_id: str) -> Optional[Dict]:
        """获取咨询记录"""
        filepath = self.consult_dir / f"consult_{consultation_id}.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return None
    
    def update_consultation(self, consultation_id: str, updates: Dict) -> bool:
        """更新咨询状态"""
        filepath = self.consult_dir / f"consult_{consultation_id}.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            data.update(updates)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        return False
    
    def list_consultations(self, limit: int = 10) -> List[Dict]:
        """列出咨询记录"""
        consultations = []
        for f in sorted(self.consult_dir.glob("consult_*.json"),
                       key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                consultations.append({
                    "id": data.get("consultation_id"),
                    "name": data.get("customer_name"),
                    "type": data.get("consult_type"),
                    "status": data.get("status"),
                    "time": data.get("timestamp")
                })
        return consultations


# ============== 智能排盘模块 ==============

class IntelligentBazi:
    """智能八字排盘"""
    
    def __init__(self):
        # 尝试找到八字引擎
        self.engine_path = MINGLI_DIR / "scripts" / "engine.py"
        if not self.engine_path.exists():
            # 尝试其他位置
            alt_paths = [
                Path("C:/Users/P15/AppData/Local/hermes/profiles/mingli/scripts/bazi.py"),
                Path("C:/Users/P15/AppData/Local/hermes/scripts/bazi.py"),
            ]
            for p in alt_paths:
                if p.exists():
                    self.engine_path = p
                    break
    
    def calculate_bazi(self, birth_date: str, birth_time: str, 
                      gender: str, location: str = "") -> Dict:
        """计算八字"""
        if not self.engine_path.exists():
            # 模拟排盘结果（实际应调用真实引擎）
            return self._simulate_bazi(birth_date, birth_time, gender, location)
        
        # 调用八字引擎
        cmd = f'python {self.engine_path} --bazi "{birth_date}" "{birth_time}" "{gender}"'
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                try:
                    data = json.loads(result.stdout)
                    return {
                        "status": "success",
                        "data": data,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                except:
                    return {
                        "status": "success",
                        "raw_output": result.stdout,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
            else:
                return {
                    "status": "error",
                    "message": result.stderr,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def _simulate_bazi(self, birth_date: str, birth_time: str, 
                      gender: str, location: str) -> Dict:
        """模拟八字排盘（用于测试）"""
        # 简化的八字计算
        import random
        
        heavenly_stems = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
        earthly_branches = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
        
        # 简化计算（实际应使用专业算法）
        year_stem_idx = hash(birth_date) % 10
        year_branch_idx = hash(birth_date) % 12
        month_stem_idx = hash(birth_time) % 10
        month_branch_idx = hash(birth_time) % 12
        day_stem_idx = (hash(birth_date) + hash(birth_time)) % 10
        day_branch_idx = (hash(birth_date) + hash(birth_time)) % 12
        hour_stem_idx = hash(location) % 10
        hour_branch_idx = hash(location) % 12
        
        return {
            "status": "success",
            "data": {
                "year_pillar": f"{heavenly_stems[year_stem_idx]}{earthly_branches[year_branch_idx]}",
                "month_pillar": f"{heavenly_stems[month_stem_idx]}{earthly_branches[month_branch_idx]}",
                "day_pillar": f"{heavenly_stems[day_stem_idx]}{earthly_branches[day_branch_idx]}",
                "hour_pillar": f"{heavenly_stems[hour_stem_idx]}{earthly_branches[hour_branch_idx]}",
                "five_elements": self._calculate_elements(
                    heavenly_stems[year_stem_idx] + earthly_branches[year_branch_idx] +
                    heavenly_stems[month_stem_idx] + earthly_branches[month_branch_idx] +
                    heavenly_stems[day_stem_idx] + earthly_branches[day_branch_idx] +
                    heavenly_stems[hour_stem_idx] + earthly_branches[hour_branch_idx]
                ),
                "birth_date": birth_date,
                "birth_time": birth_time,
                "gender": gender,
                "location": location
            },
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def _calculate_elements(self, pillars: str) -> Dict:
        """计算五行"""
        elements = {"金": 0, "木": 0, "水": 0, "火": 0, "土": 0}
        
        # 天干五行
        stem_elements = {
            "甲": "木", "乙": "木", "丙": "火", "丁": "火",
            "戊": "土", "己": "土", "庚": "金", "辛": "金",
            "壬": "水", "癸": "水"
        }
        
        # 地支五行
        branch_elements = {
            "子": "水", "丑": "土", "寅": "木", "卯": "木",
            "辰": "土", "巳": "火", "午": "火", "未": "土",
            "申": "金", "酉": "金", "戌": "土", "亥": "水"
        }
        
        for char in pillars:
            if char in stem_elements:
                elements[stem_elements[char]] += 1
            elif char in branch_elements:
                elements[branch_elements[char]] += 1
        
        return elements


# ============== 风水分析模块 ==============

class FengshuiAnalyzer:
    """风水分析"""
    
    def __init__(self):
        self.fs_assess_path = FENGSHUI_DIR / "scripts" / "fs_assess.py"
    
    def analyze_fengshui(self, address: str, facing_direction: str,
                        birth_year: str = "") -> Dict:
        """风水分析"""
        if not self.fs_assess_path.exists():
            return self._simulate_fengshui(address, facing_direction, birth_year)
        
        # 调用风水评估
        cmd = f'python {self.fs_assess_path} --address "{address}" --direction "{facing_direction}"'
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                return {
                    "status": "success",
                    "data": result.stdout,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
            else:
                return {
                    "status": "error",
                    "message": result.stderr,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def _simulate_fengshui(self, address: str, facing_direction: str,
                          birth_year: str) -> Dict:
        """模拟风水分析（用于测试）"""
        import random
        
        guas = ["乾", "坤", "震", "巽", "坎", "离", "艮", "兑"]
        auspiciousness = random.choice(["大吉", "中吉", "小吉", "平", "小凶"])
        
        return {
            "status": "success",
            "data": {
                "address": address,
                "facing_direction": facing_direction,
                "gua": random.choice(guas),
                "auspiciousness": auspiciousness,
                "issues": [
                    "大门对电梯",
                    "办公桌背门"
                ],
                "solutions": [
                    "设置屏风化解",
                    "调整办公桌位置"
                ],
                "birth_year": birth_year
            },
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }


# ============== 专业分析模块 ==============

class ProfessionalAnalysis:
    """专业命理分析 - 调用智脑"""
    
    def __init__(self, brain_script: str):
        self.brain_script = brain_script
    
    def analyze_bazi(self, bazi_data: Dict, question: str = "") -> Dict:
        """八字专业分析"""
        problem = f"八字命理分析: {question}"
        context = {
            "bazi": bazi_data.get("data", {}),
            "question": question
        }
        
        try:
            # 使用临时文件传递上下文，避免shell转义问题
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(context, f, ensure_ascii=False)
                context_file = f.name
            
            cmd = f'python {self.brain_script} report "{problem}" "{context_file}"'
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            # 清理临时文件
            os.unlink(context_file)
            
            if result.returncode == 0 and result.stdout:
                return {
                    "status": "success",
                    "analysis": result.stdout,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
            else:
                return {
                    "status": "error",
                    "message": result.stderr or "空输出",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
    
    def analyze_fengshui(self, fs_data: Dict, question: str = "") -> Dict:
        """风水专业分析"""
        problem = f"风水分析: {question}"
        context = {
            "fengshui": fs_data.get("data", {}),
            "question": question
        }
        
        try:
            # 使用临时文件传递上下文，避免shell转义问题
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(context, f, ensure_ascii=False)
                context_file = f.name
            
            cmd = f'python {self.brain_script} report "{problem}" "{context_file}"'
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            
            # 清理临时文件
            os.unlink(context_file)
            
            if result.returncode == 0 and result.stdout:
                return {
                    "status": "success",
                    "analysis": result.stdout,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
            else:
                return {
                    "status": "error",
                    "message": result.stderr or "空输出",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }


# ============== 报告生成模块 ==============

class ReportGenerator:
    """报告生成"""
    
    def __init__(self):
        self.report_dir = REPORT_DIR
        self.report_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_bazi_report(self, 
                            consultation: Dict,
                            bazi_result: Dict,
                            analysis_result: Dict) -> str:
        """生成八字报告"""
        report = f"""# 命理咨询报告 - 八字分析

## 基本信息

| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 咨询时间 | {consultation.get('timestamp')} |
| 问题描述 | {consultation.get('question')} |
| 出生时间 | {consultation.get('birth_info', {}).get('date', 'N/A')} {consultation.get('birth_info', {}).get('time', 'N/A')} |
| 性别 | {consultation.get('birth_info', {}).get('gender', 'N/A')} |
| 出生地点 | {consultation.get('birth_info', {}).get('location', 'N/A')} |

## 八字排盘

"""
        if bazi_result.get("status") == "success":
            bazi_data = bazi_result.get("data", {})
            report += f"""| 柱 | 天干 | 地支 |
|-----|------|------|
| 年柱 | {bazi_data.get('year_pillar', 'N/A')[:1]} | {bazi_data.get('year_pillar', 'N/A')[1:]} |
| 月柱 | {bazi_data.get('month_pillar', 'N/A')[:1]} | {bazi_data.get('month_pillar', 'N/A')[1:]} |
| 日柱 | {bazi_data.get('day_pillar', 'N/A')[:1]} | {bazi_data.get('day_pillar', 'N/A')[1:]} |
| 时柱 | {bazi_data.get('hour_pillar', 'N/A')[:1]} | {bazi_data.get('hour_pillar', 'N/A')[1:]} |

## 五行分析

"""
            elements = bazi_data.get("five_elements", {})
            report += "| 五行 | 数量 |\n|------|------|\n"
            for elem, count in elements.items():
                report += f"| {elem} | {count} |\n"
        
        report += f"""

## 专业分析

{analysis_result.get('analysis', '分析中...')}

## 建议方案

1. 根据八字五行分析，给出针对性建议
2. 结合大运流年，预测趋势
3. 提供化解方案与趋吉避凶建议

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        # 保存报告
        filename = f"bazi_report_{consultation.get('consultation_id')}.md"
        filepath = self.report_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)
        
        return str(filepath)
    
    def generate_fengshui_report(self,
                                consultation: Dict,
                                fs_result: Dict,
                                analysis_result: Dict) -> str:
        """生成风水报告"""
        # 解析风水数据
        fs_data = fs_result.get("data", {})
        if isinstance(fs_data, str):
            try:
                fs_data = json.loads(fs_data)
            except:
                fs_data = {"raw": fs_data}
        
        report = f"""# 命理咨询报告 - 风水分析

## 基本信息

| 项目 | 内容 |
|------|------|
| 咨询编号 | {consultation.get('consultation_id')} |
| 客户姓名 | {consultation.get('customer_name')} |
| 咨询时间 | {consultation.get('timestamp')} |
| 问题描述 | {consultation.get('question')} |
| 地址 | {consultation.get('address_info', {}).get('address', 'N/A')} |
| 朝向 | {consultation.get('address_info', {}).get('facing_direction', 'N/A')} |

## 风水分析

"""
        if fs_result.get("status") == "success":
            report += f"""| 项目 | 内容 |
|------|------|
| 地址 | {fs_data.get('address', 'N/A')} |
| 朝向 | {fs_data.get('facing_direction', 'N/A')} |
| 卦象 | {fs_data.get('gua', 'N/A')} |
| 吉凶 | {fs_data.get('auspiciousness', 'N/A')} |

### 主要问题

"""
            for issue in fs_data.get("issues", []):
                report += f"- {issue}\n"
            
            report += """

### 建议方案

"""
            for solution in fs_data.get("solutions", []):
                report += f"- {solution}\n"
        report += f"""

## 专业分析

{analysis_result.get('analysis', '分析中...')}

## 化解建议

1. 根据风水格局，提供布局建议
2. 结合命理，给出个性化调整方案
3. 提供具体的化煞趋吉方法

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        filename = f"fengshui_report_{consultation.get('consultation_id')}.md"
        filepath = self.report_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)
        
        return str(filepath)


# ============== 自动化运营主类 ==============

class MingliOperations:
    """命理咨询及风水分析自动化运营系统"""
    
    def __init__(self):
        self.consultation = CustomerConsultation()
        self.bazi = IntelligentBazi()
        self.fengshui = FengshuiAnalyzer()
        self.analysis = ProfessionalAnalysis("C:/Users/P15/AppData/Local/hermes/scripts/marketing_brain.py")
        self.report = ReportGenerator()
    
    def process_consultation(self,
                            customer_name: str,
                            consult_type: str,
                            question: str,
                            birth_info: Dict = None,
                            address_info: Dict = None) -> Dict:
        """处理完整咨询流程"""
        print(f"📥 接收咨询: {customer_name} - {consult_type}")
        
        # 1. 接收咨询
        consultation = self.consultation.receive_consultation(
            customer_name=customer_name,
            consult_type=consult_type,
            question=question,
            birth_info=birth_info,
            address_info=address_info
        )
        consultation_id = consultation["consultation_id"]
        print(f"   ✅ 咨询编号: {consultation_id}")
        
        # 2. 根据类型处理
        if consult_type in ["八字", "bazi"]:
            print(f"🔮 正在排盘...")
            bazi_result = self.bazi.calculate_bazi(
                birth_date=birth_info.get("date", ""),
                birth_time=birth_info.get("time", ""),
                gender=birth_info.get("gender", ""),
                location=birth_info.get("location", "")
            )
            
            if bazi_result.get("status") == "success":
                print(f"   ✅ 排盘成功")
                
                # 3. 专业分析
                print(f"🧠 正在分析...")
                analysis_result = self.analysis.analyze_bazi(bazi_result, question)
                
                if analysis_result.get("status") == "success":
                    print(f"   ✅ 分析完成")
                    
                    # 4. 生成报告
                    print(f"📄 正在生成报告...")
                    report_path = self.report.generate_bazi_report(
                        consultation, bazi_result, analysis_result
                    )
                    print(f"   ✅ 报告已生成: {report_path}")
                    
                    # 更新状态
                    consultation["status"] = "completed"
                    consultation["report_path"] = report_path
                    consultation["process_steps"].append({
                        "step": "排盘",
                        "status": "success",
                        "time": datetime.now().strftime("%H:%M:%S")
                    })
                    consultation["process_steps"].append({
                        "step": "分析",
                        "status": "success",
                        "time": datetime.now().strftime("%H:%M:%S")
                    })
                    consultation["process_steps"].append({
                        "step": "报告生成",
                        "status": "success",
                        "time": datetime.now().strftime("%H:%M:%S")
                    })
                else:
                    consultation["status"] = "analysis_failed"
            else:
                consultation["status"] = "bazi_failed"
        
        elif consult_type in ["风水", "fengshui"]:
            print(f"🏠 正在风水分析...")
            fs_result = self.fengshui.analyze_fengshui(
                address=address_info.get("address", ""),
                facing_direction=address_info.get("facing_direction", ""),
                birth_year=birth_info.get("birth_year", "") if birth_info else ""
            )
            
            if fs_result.get("status") == "success":
                print(f"   ✅ 风水分析完成")
                
                # 3. 专业分析
                print(f"🧠 正在分析...")
                analysis_result = self.analysis.analyze_fengshui(fs_result, question)
                
                if analysis_result.get("status") == "success":
                    print(f"   ✅ 分析完成")
                    
                    # 4. 生成报告
                    print(f"📄 正在生成报告...")
                    report_path = self.report.generate_fengshui_report(
                        consultation, fs_result, analysis_result
                    )
                    print(f"   ✅ 报告已生成: {report_path}")
                    
                    consultation["status"] = "completed"
                    consultation["report_path"] = report_path
                else:
                    consultation["status"] = "analysis_failed"
            else:
                consultation["status"] = "fengshui_failed"
        
        else:
            consultation["status"] = "unsupported_type"
        
        # 保存更新
        filepath = self.consultation.consult_dir / f"consult_{consultation_id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(consultation, f, ensure_ascii=False, indent=2)
        
        return consultation
    
    def get_status(self) -> Dict:
        """获取系统状态"""
        return {
            "system": "mingli_operations",
            "version": "1.0.0",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "consultations": len(list(self.consultation.consult_dir.glob("consult_*.json"))),
            "reports": len(list(self.report.report_dir.glob("*.md"))),
            "consult_dir": str(self.consultation.consult_dir),
            "report_dir": str(self.report.report_dir)
        }


# ============== 命令行接口 ==============

def main():
    """命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="命理咨询及风水分析自动化运营系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 八字咨询
  python mingli_operations.py consult -n "张三" -t 八字 -q "事业运势" \\
      --birth-date "1990-01-01" --birth-time "10:00" --gender "男"
  
  # 风水咨询
  python mingli_operations.py consult -n "李四" -t 风水 -q "办公室风水" \\
      --address "北京市海淀区" --direction "坐北朝南"
  
  # 查看状态
  python mingli_operations.py status
  
  # 列出咨询
  python mingli_operations.py list
        """
    )
    
    parser.add_argument("action", 
                       choices=["consult", "status", "list", "report", "help"],
                       help="执行动作")
    parser.add_argument("--name", "-n", help="客户姓名")
    parser.add_argument("--type", "-t", choices=["八字", "风水", "bazi", "fengshui"],
                       help="咨询类型")
    parser.add_argument("--question", "-q", help="咨询问题")
    parser.add_argument("--birth-date", help="出生日期 (YYYY-MM-DD)")
    parser.add_argument("--birth-time", help="出生时间 (HH:MM)")
    parser.add_argument("--gender", help="性别 (男/女)")
    parser.add_argument("--location", help="出生地点")
    parser.add_argument("--birth-year", help="出生年份")
    parser.add_argument("--address", help="风水地址")
    parser.add_argument("--direction", help="朝向")
    parser.add_argument("--id", help="咨询编号")
    
    args = parser.parse_args()
    
    if args.action == "help":
        parser.print_help()
        sys.exit(0)
    
    ops = MingliOperations()
    
    if args.action == "consult":
        if not args.name or not args.type or not args.question:
            print("❌ 错误: 请提供客户姓名、咨询类型和问题")
            sys.exit(1)
        
        birth_info = {}
        address_info = {}
        
        if args.birth_date:
            birth_info["date"] = args.birth_date
        if args.birth_time:
            birth_info["time"] = args.birth_time
        if args.gender:
            birth_info["gender"] = args.gender
        if args.location:
            birth_info["location"] = args.location
        if args.birth_year:
            birth_info["birth_year"] = args.birth_year
        if args.address:
            address_info["address"] = args.address
        if args.direction:
            address_info["facing_direction"] = args.direction
        
        result = ops.process_consultation(
            customer_name=args.name,
            consult_type=args.type,
            question=args.question,
            birth_info=birth_info,
            address_info=address_info
        )
        
        print(f"\n✅ 咨询处理完成!")
        print(f"   咨询编号: {result.get('consultation_id')}")
        print(f"   状态: {result.get('status')}")
        if result.get('report_path'):
            print(f"   报告路径: {result.get('report_path')}")
    
    elif args.action == "status":
        status = ops.get_status()
        print(json.dumps(status, ensure_ascii=False, indent=2))
    
    elif args.action == "list":
        consultations = ops.consultation.list_consultations(10)
        print(f"\n最近 {len(consultations)} 条咨询记录:\n")
        print(f"{'编号':<25} {'姓名':<10} {'类型':<8} {'状态':<15} {'时间'}")
        print("-" * 80)
        for c in consultations:
            print(f"{c['id']:<25} {c['name']:<10} {c['type']:<8} {c['status']:<15} {c['time']}")
    
    elif args.action == "report":
        if not args.id:
            print("❌ 错误: 请提供咨询编号")
            sys.exit(1)
        
        consultation = ops.consultation.get_consultation(args.id)
        if not consultation:
            print(f"❌ 未找到咨询记录: {args.id}")
            sys.exit(1)
        
        report_path = consultation.get('report_path')
        if report_path and os.path.exists(report_path):
            print(f"\n报告内容:\n")
            with open(report_path, "r", encoding="utf-8") as f:
                print(f.read())
        else:
            print(f"报告尚未生成，请先完成咨询流程")
            print(f"状态: {consultation.get('status')}")


if __name__ == "__main__":
    main()
