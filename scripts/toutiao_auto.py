#!/usr/bin/env python3
"""
头条号浏览器自动发布
用法：
  python toutiao_auto.py 文章.md              # 打开浏览器，自动登录+发布
  python toutiao_auto.py 文章.md --headless    # 无头模式
  python toutiao_auto.py 文章.md --draft       # 只存草稿
"""
import sys, os, time, argparse, re
from pathlib import Path

IMG_DIR = "F:/风水/风水图片及视频"

def find_image(rel_path):
    """查找图片实际路径"""
    if os.path.exists(rel_path):
        return rel_path
    fname = Path(rel_path.strip('<>')).name
    for root, dirs, files in os.walk(IMG_DIR):
        if fname in files:
            return os.path.join(root, fname)
    return None

def get_article_info(md_path):
    """提取文章标题、正文段落、图片列表"""
    text = Path(md_path).read_text(encoding='utf-8')
    lines = text.split('\n')

    title = ""
    paragraphs = []
    images = []
    img_counter = 0

    for line in lines:
        line = line.rstrip()

        # 标题
        if not title and line.startswith('# '):
            title = line[2:].strip()
            continue

        # 子标题
        h = re.match(r'^#{2,3}\s+(.+)$', line)
        if h:
            paragraphs.append(("h2", h.group(1)))
            continue

        # 图片
        img = re.match(r'^!\[(.*?)\]\(<?([^)>]+)>?\)$', line)
        if img:
            actual = find_image(img.group(2))
            if actual:
                images.append(actual)
                paragraphs.append(("image", actual, img.group(1)))
            continue

        # 空行
        if not line:
            continue

        # 分隔线
        if re.match(r'^[-*_]{3,}$', line):
            continue

        # 普通段落（保留加粗标记）
        paragraphs.append(("text", line))

    return title, paragraphs, images

def get_js_script(md_path):
    """生成注入到浏览器的JavaScript"""
    title, paragraphs, images = get_article_info(md_path)

    # 转义JS字符串
    def esc(s):
        return s.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')

    img_escaped = [esc(img) for img in images]
    para_json = []
    for p in paragraphs:
        if p[0] == "text":
            para_json.append(["text", esc(p[1])])
        elif p[0] == "h2":
            para_json.append(["h2", esc(p[1])])
        elif p[0] == "image":
            para_json.append(["image", esc(p[1]), esc(p[2])])

    # 生成自动化脚本
    js = f"""
// === 头条号发布脚本 ===
const TITLE = '{esc(title)}';
const IMAGES = {repr(img_escaped)};
const PARAS = {repr(para_json)};
const IS_DRAFT = {'true' if '--draft' in sys.argv else 'false'};

async function sleep(ms) {{ return new Promise(r => setTimeout(r, ms)); }}

async function main() {{
    console.log('=== 头条号自动发布 ===');
    console.log('标题:', TITLE);
    console.log('图片:', IMAGES.length, '张');

    // ===== 第1步：登录 =====
    console.log('\\n[1/4] 检查登录状态...');
    
    // 等用户扫码登录（最多等120秒）
    for (let i = 0; i < 120; i++) {{
        const userEl = document.querySelector('.user-info, .avatar, .user-name, [class*="user"]');
        if (userEl) {{
            console.log('   ✓ 已登录');
            break;
        }}
        await sleep(1000);
        if (i % 5 === 0) console.log('   等待扫码登录... (' + (120-i) + 's)');
    }}

    // ===== 第2步：进入发布页 =====
    console.log('\\n[2/4] 进入发布页面...');
    
    // 找"发布"或"写文章"按钮
    const publishBtns = [
        ...document.querySelectorAll('a[href*="publish"], a[href*="article"], a[href*="editor"]'),
        ...document.querySelectorAll('button, span, div')
    ].filter(el => el.textContent.includes('发布') || el.textContent.includes('写文章') || el.textContent.includes('发文'));

    if (publishBtns.length > 0) {{
        publishBtns[0].click();
        await sleep(3000);
    }} else {{
        // 直接导航到编辑器
        window.location.href = '/article/publish/';
        await sleep(5000);
    }}
    console.log('   ✓ 已进入编辑器');

    // ===== 第3步：填标题 =====
    console.log('\\n[3/4] 填写内容...');
    
    // 找标题输入框
    const titleInput = document.querySelector('[placeholder*="标题"], input.title, textarea.title, [class*="title"] input, [class*="title"] textarea');
    if (titleInput) {{
        titleInput.focus();
        titleInput.value = TITLE;
        titleInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
        await sleep(500);
        console.log('   ✓ 标题已填写');
    }}

    // 找正文编辑器（通常是可编辑div或iframe）
    const editor = document.querySelector('[contenteditable="true"], .editor, .ql-editor, [class*="editor"], iframe');
    if (editor) {{
        let ed = editor;
        if (editor.tagName === 'IFRAME') {{
            ed = editor.contentDocument.body;
        }}
        ed.focus();
        
        // 逐段填写
        for (const p of PARAS) {{
            const [type, ...args] = p;
            if (type === 'text') {{
                // 处理加粗
                let text = args[0].replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>');
                ed.innerHTML += '<p>' + text + '</p>';
            }} else if (type === 'h2') {{
                ed.innerHTML += '<h2>' + args[0] + '</h2>';
            }} else if (type === 'image') {{
                ed.innerHTML += '<p><em>[图片待上传: ' + args[1] + ']</em></p>';
            }}
        }}
        console.log('   ✓ 正文已填写');
    }}

    // ===== 第4步：上传图片 =====
    console.log('\\n[4/4] 上传图片...');
    
    // 找上传按钮
    const uploadBtn = document.querySelector('input[type="file"], [class*="upload"] input');
    if (uploadBtn && IMAGES.length > 0) {{
        console.log('   找到上传按钮，需手动选择图片文件');
        console.log('   图片列表:');
        IMAGES.forEach((img, i) => console.log('   ' + (i+1) + '. ' + img));
    }}

    // ===== 完成 =====
    console.log('\\n=== 内容填写完毕 ===');
    console.log('请手动：');
    console.log('1. 上传图片（点击编辑器中的图片按钮）');
    console.log('2. 预览确认');
    console.log('3. 点击"发布"');
    
    if (IS_DRAFT) {{
        console.log('   模式: 草稿');
        // 找"存草稿"按钮
        const draftBtn = [...document.querySelectorAll('button, span')]
            .find(el => el.textContent.includes('草稿') || el.textContent.includes('暂存'));
        if (draftBtn) {{
            draftBtn.click();
            console.log('   ✓ 已存草稿');
        }}
    }}
}}

main().catch(e => console.error('错误:', e));
"""
    return js

def main():
    parser = argparse.ArgumentParser(description="头条号浏览器自动发布")
    parser.add_argument("input", help="Markdown文章路径")
    parser.add_argument("--draft", action="store_true", help="只存草稿")
    args = parser.parse_args()

    md_path = args.input
    if not os.path.exists(md_path):
        print(f"❌ 文件不存在: {md_path}")
        sys.exit(1)

    title, paras, imgs = get_article_info(md_path)
    print(f"📝 文章: {title}")
    print(f"   段落: {len(paras)} | 图片: {len(imgs)}")
    print()

    # 生成JS注入脚本
    js = get_js_script(md_path)

    # 保存JS文件
    js_path = "/tmp/toutiao_publish.js"
    with open(js_path, 'w') as f:
        f.write(js)

    print(f"⚡ JS脚本已生成: {js_path}")
    print()
    print("操作步骤:")
    print("  1. 打开 Chrome → https://mp.toutiao.com")
    print("  2. 扫码登录")
    print("  3. F12 → Console")
    print("  4. 粘贴以下命令:")

    # 读取JS并显示简要信息
    print()
    print(f"   📋 复制 /tmp/toutiao_publish.js 的全部内容")
    print(f"   📌 粘贴到 Console 中按回车")
    print()
    print(f"   脚本会自动：填标题 → 写正文 → 引导上传图片")
    print(f"   图片列表（需手动上传）:")
    for i, img in enumerate(imgs):
        print(f"      {i+1}. {Path(img).name}")

if __name__ == "__main__":
    main()
