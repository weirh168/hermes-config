#!/usr/bin/env python3
"""
酸菜文章发布脚本（稳定版）
功能：MD→DOCX转换 → WPS打开 → 微信推送（文件附件）
用法：python sauerkraut-publish.py <md文件路径>
      python sauerkraut-publish.py --dir <目录>   # 批量发布目录下所有md文件

稳定性保障：
  - 文件被锁时自动用新文件名（+时间戳）
  - WPS锁文件自动清理
  - 微信推送失败自动降级为文字
  - 每一步有错误捕获，不影响后续步骤
"""
import os, sys, subprocess, re, json, time
from pathlib import Path
from datetime import datetime

# ===== 配置（只读不改） =====
WPS_PATH = r'F:\c盘瘦身搬家目录(勿删改)\软件\WPS Office\安装目录\501\12.1.0.25865\office6\wps.exe'
WEIXIN_SCRIPT = 'C:/Users/P15/AppData/Local/hermes/scripts/sauerkraut-wechat-push.py'
IMG_TEMP_DIR = 'C:\\Users\\P15\\AppData\\Local\\Temp\\sauerkraut_pic'
IMG_WSL_DIR = 'C:/Users/P15/AppData/Local/Temp/sauerkraut_pic'

def wsl_to_win(wsl_path):
    """将WSL路径转为Windows路径，供PowerShell使用"""
    wsl_path = os.path.abspath(wsl_path)
    if wsl_path.startswith('E:/'):
        return wsl_path.replace('E:/', 'E:\\').replace('/', '\\')
    elif wsl_path.startswith('F:/'):
        return wsl_path.replace('F:/', 'F:\\').replace('/', '\\')
    elif wsl_path.startswith('C:/'):
        return wsl_path.replace('C:/', 'C:\\').replace('/', '\\')
    return wsl_path

def safe_path(path):
    """安全写入：文件被锁时自动加时间戳"""
    path = os.path.abspath(path)
    # 检查是否可写
    if os.path.exists(path):
        try:
            with open(path, 'ab') as f:
                pass
            return path  # 可写
        except (PermissionError, OSError):
            # 被锁了，加时间戳
            base, ext = os.path.splitext(path)
            new_path = f"{base}_{datetime.now().strftime('%H%M%S')}{ext}"
            print(f"  ⚠️ 文件被锁，改用: {os.path.basename(new_path)}")
            return new_path
    return path

def md_to_docx(md_path):
    """将MD转为DOCX（含图片嵌入）"""
    md_path = os.path.abspath(md_path)
    docx_path = md_path.rsplit('.', 1)[0] + '.docx'
    
    # 如果DOCX已存在且比MD新，跳过
    if os.path.exists(docx_path):
        try:
            if os.path.getmtime(docx_path) > os.path.getmtime(md_path):
                print(f"  ⏭️ DOCX已更新，跳过: {os.path.basename(docx_path)}")
                return docx_path
        except OSError:
            pass  # 被锁了，继续重新生成
    
    # 清理WPS锁文件
    lock_file = os.path.join(os.path.dirname(docx_path), '~$' + os.path.basename(docx_path))
    if os.path.exists(lock_file):
        try:
            os.remove(lock_file)
            print(f"  🧹 清理WPS锁文件")
        except OSError:
            pass
    
    print(f"  📝 转换: {os.path.basename(md_path)}")
    
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor, Emu
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'python-docx', '-q'], timeout=30)
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor, Emu
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
    
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    doc = Document()
    style = doc.styles['Normal']
    style.font.name = '微软雅黑'
    style.font.size = Pt(11)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    img_count = 0
    sections = content.split('\n---\n')
    
    for sec in sections:
        lines = sec.strip().split('\n')
        for line in lines:
            line = line.rstrip()
            if not line:
                continue
            
            # 图片行: ![alt](path) 或 ![alt](<path>)
            img_match = re.match(r'!\[([^\]]*)\]\(<?([^)>]+)>?\)', line)
            if img_match:
                alt_text = img_match.group(1)
                img_path = img_match.group(2)
                resolved_path = None
                
                candidates = [
                    img_path,
                    img_path.replace('C:/Users/P15/AppData/Local/Temp/', 'C:/Users/P15/AppData/Local/Temp/'),
                    img_path.replace('\\', '/'),
                    re.sub(r'^[A-Z]:/', lambda m: f'/mnt/{m.group(0)[0].lower()}/', img_path.replace('\\', '/')),
                ]
                img_name = os.path.basename(img_path)
                for root, dirs, files in os.walk('E:/课程/知识库/05_图片素材/images/'):
                    if img_name in files:
                        candidates.insert(0, os.path.join(root, img_name))
                
                for cp in candidates:
                    cp = cp.replace('\\', '/')
                    if os.path.exists(cp):
                        resolved_path = cp
                        break
                
                if resolved_path and os.path.getsize(resolved_path) > 1000:
                    try:
                        img_count += 1
                        doc.add_picture(resolved_path, width=Inches(5))
                        last_paragraph = doc.paragraphs[-1]
                        last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        print(f"  🖼️ 已嵌入: {os.path.basename(resolved_path)}")
                    except Exception as e:
                        print(f"    ⚠️ 图片插入失败: {os.path.basename(resolved_path)} - {e}")
                else:
                    print(f"    ⚠️ 图片不存在: {img_path}")
                continue
            
            if line.startswith('# '):
                doc.add_heading(line[2:].lstrip('* '), level=1)
            elif len(line) >= 2 and line[0] == '#' and line[1].isdigit():
                tags = [t.strip() for t in line.strip().split('#') if t.strip()]
                if tags:
                    p = doc.add_paragraph()
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for tag in tags:
                        run = p.add_run(f'#{tag} ')
                        run.font.color.rgb = RGBColor(0, 102, 204)
                        run.font.size = Pt(10)
            elif line.startswith('## '):
                doc.add_heading(line[3:].lstrip('* '), level=2)
            elif line.startswith('### '):
                doc.add_heading(line[4:].lstrip('* '), level=3)
            elif line.startswith('**') and line.endswith('**'):
                p = doc.add_paragraph()
                run = p.add_run(line.strip('*'))
                run.bold = True
            elif line.startswith('> '):
                p = doc.add_paragraph(line[2:])
                run = p.runs[0] if p.runs else p.add_run()
                run.italic = True
                run.font.color.rgb = RGBColor(100, 100, 100)
                run.font.size = Pt(10)
            elif line.startswith('- '):
                text = re.sub(r' #\S+', '', line[2:])
                doc.add_paragraph(text, style='List Bullet')
            elif line.startswith(('1️⃣', '2️⃣', '3️⃣', '4️⃣')):
                doc.add_paragraph(line)
            elif len(line) > 5 and not line.startswith('#'):
                doc.add_paragraph(line)
    
    if img_count == 0:
        print("  ⚠️ 未嵌入任何图片（文章可能没有配图引用）")
    
    # 安全写入（被锁时自动换名）
    final_path = safe_path(docx_path)
    doc.save(final_path)
    print(f"  ✅ 已保存: {os.path.basename(final_path)} ({os.path.getsize(final_path)} bytes, {img_count}张图)")
    return final_path

def wps_open_windows(docx_path):
    """在Windows中用WPS打开文档（异步启动，不阻塞）"""
    docx_path = os.path.abspath(docx_path)
    win_path = wsl_to_win(docx_path)
    
    # 方案A：WPS精准启动
    try:
        subprocess.run(
            ['powershell.exe', '-Command',
             f'Start-Process -FilePath "{WPS_PATH}" -ArgumentList "{win_path}"'],
            capture_output=True, timeout=5
        )
        print(f"  🖥️ WPS已打开: {os.path.basename(docx_path)}")
        return True
    except Exception:
        pass
    
    # 方案B：默认程序
    try:
        subprocess.run(
            ['powershell.exe', '-Command',
             f'Start-Process -FilePath "{win_path}"'],
            capture_output=True, timeout=5
        )
        print(f"  🖥️ 默认程序已打开: {os.path.basename(docx_path)}")
        return True
    except Exception as e:
        print(f"  ⚠️ 打开文档失败: {e}")
        return False

def wechat_push(md_path, docx_path=None, title=None):
    """推送文件到微信（以文件附件形式），失败自动降级文字"""
    filename = os.path.basename(md_path)
    if not title:
        title = filename.replace('.md', '').replace('_', ' ')
    
    if not docx_path:
        docx_path = md_path.rsplit('.', 1)[0] + '.docx'
    file_to_send = docx_path if docx_path and os.path.exists(docx_path) else md_path
    if docx_path and file_to_send == md_path:
        time.sleep(0.5)
        if os.path.exists(docx_path):
            file_to_send = docx_path
    
    retry_wait = 35
    for attempt in range(2):
        try:
            r = subprocess.run(
                ['python3', WEIXIN_SCRIPT, '--file', file_to_send],
                capture_output=True, text=True, timeout=30
            )
            if r.returncode == 0:
                print(f"  📱 文件已发送到微信: {os.path.basename(file_to_send)}")
                return
            error_msg = r.stderr[:100] if r.stderr else '未知错误'
            if 'rate limited' in error_msg.lower() or 'cooldown' in error_msg.lower():
                if attempt == 0:
                    print(f"  ⚠️ 微信限流，等待{retry_wait}秒重试...")
                    time.sleep(retry_wait)
                    continue
            print(f"  ⚠️ 微信推送失败({error_msg})")
            break
        except subprocess.TimeoutExpired:
            if attempt == 0:
                print(f"  ⚠️ 微信推送超时，等待{retry_wait}秒重试...")
                time.sleep(retry_wait)
                continue
            print(f"  ⚠️ 微信推送超时")
            break
        except Exception as e:
            print(f"  ⚠️ 微信推送异常: {e}")
            break
    
    # 降级为文字推送
    print(f"  📱 降级为文字推送...")
    try:
        win_path = wsl_to_win(file_to_send)
        subprocess.run(
            ['python3', WEIXIN_SCRIPT, '--subject', f'📄 {title}',
             f'文章已生成: {win_path}'],
            capture_output=True, timeout=15
        )
        print(f"  📱 文字推送完成")
    except:
        pass

def publish_single(md_path):
    """发布单个MD文件（三步：转换→打开→推送）"""
    print(f"\n{'='*50}")
    print(f"发布: {os.path.basename(md_path)}")
    print(f"{'='*50}")
    
    if not os.path.exists(md_path):
        print(f"❌ 文件不存在: {md_path}")
        return False
    
    # 1. MD转DOCX（含配图）
    try:
        docx_path = md_to_docx(md_path)
    except Exception as e:
        print(f"❌ DOCX转换失败: {e}")
        return False
    
    # 2. WPS打开（失败不影响发布）
    try:
        wps_open_windows(docx_path)
    except Exception as e:
        print(f"  ⚠️ WPS打开异常: {e}")
    
    # 3. 微信推送（失败不影响本地保存）
    try:
        title = os.path.basename(md_path).replace('.md', '').replace('_', ' ')
        wechat_push(md_path, title)
    except Exception as e:
        print(f"  ⚠️ 微信推送异常: {e}")
    
    print(f"✅ 发布完成\n")
    return True

def publish_batch(directory):
    """批量发布目录下所有md文件"""
    directory = os.path.abspath(directory)
    if not os.path.isdir(directory):
        print(f"❌ 目录不存在: {directory}")
        return
    
    md_files = sorted([f for f in Path(directory).glob('*.md') if '发布' not in f.name])
    
    if not md_files:
        print(f"❌ 目录中没有md文件: {directory}")
        return
    
    print(f"\n📂 批量发布: {directory}")
    print(f"   共 {len(md_files)} 个文件")
    
    success = 0
    for f in md_files:
        if publish_single(str(f)):
            success += 1
        time.sleep(2)  # 间隔2秒防限流
    
    print(f"\n📊 批量发布完成: {success}/{len(md_files)} 成功")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法:")
        print("  python sauerkraut-publish.py <md文件路径>")
        print("  python sauerkraut-publish.py --dir <目录>")
        sys.exit(1)
    
    if sys.argv[1] == '--dir' and len(sys.argv) >= 3:
        publish_batch(sys.argv[2])
    else:
        publish_single(sys.argv[1])
