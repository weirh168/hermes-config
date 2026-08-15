#!/usr/bin/env python3
"""
公众号自动发布：MD文章 → 上传图片 → 创建草稿 → 发布

前置条件：
1. 公众号 AppID / AppSecret 填入下方配置
2. 公众号已开通「群发」权限（订阅号每天1次）

用法：
  python mp_publish.py 文章.md                     # 创建草稿（不群发）
  python mp_publish.py 文章.md --publish            # 创建草稿并群发
  python mp_publish.py 文章.md --preview 微信号      # 发送预览到指定微信
"""
import json, urllib.request, os, sys, time, argparse, re
from pathlib import Path

# ========== 配置（拿到AppID/AppSecret后填这里）==========
APPID = "wxffe83d3b9060d19a"
APPSECRET = "5e7c7ceb6e2e04e68e52e55750fcb323"

# ========== 公众号API ==========
API_BASE = "https://api.weixin.qq.com/cgi-bin"
TOKEN_FILE = "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/wechat_mp_token.json"

def get_access_token():
    """获取/刷新access_token（有效期2小时，自动缓存）"""
    # 检查缓存
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE) as f:
            cache = json.load(f)
        if cache.get("expires", 0) > time.time():
            return cache["token"]

    # 获取新token
    url = f"{API_BASE}/token?grant_type=client_credential&appid={APPID}&secret={APPSECRET}"
    resp = urllib.request.urlopen(url)
    data = json.loads(resp.read())

    if "access_token" not in data:
        raise RuntimeError(f"获取token失败: {data}")

    token = data["access_token"]
    # 缓存（提前5分钟过期）
    with open(TOKEN_FILE, 'w') as f:
        json.dump({"token": token, "expires": time.time() + 7100}, f)

    return token

def upload_image(token, img_path):
    """上传图片到公众号素材库，返回media_id"""
    import base64
    boundary = "----WebKitFormBoundary7MA4YWxk"

    filename = Path(img_path).name
    with open(img_path, 'rb') as f:
        img_data = f.read()

    # 压缩大图
    if len(img_data) > 2 * 1024 * 1024:
        import cv2, tempfile
        img = cv2.imread(img_path)
        h, w = img.shape[:2]
        if max(h, w) > 1200:
            scale = 1200 / max(h, w)
            img = cv2.resize(img, (int(w*scale), int(h*scale)))
        tmp = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        cv2.imwrite(tmp.name, img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        with open(tmp.name, 'rb') as f:
            img_data = f.read()
        os.unlink(tmp.name)

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="media"; filename="{filename}"; filelength={len(img_data)}\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode() + img_data + f"\r\n--{boundary}--\r\n".encode()

    url = f"https://api.weixin.qq.com/cgi-bin/material/add_material?access_token={token}&type=image"
    req = urllib.request.Request(url, data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST")
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read())

    if "media_id" not in result:
        raise RuntimeError(f"上传图片失败: {result}")
    return result["media_id"], result.get("url", "")

def get_image_dimensions(path):
    """获取图片宽高"""
    try:
        import cv2
        img = cv2.imread(path)
        if img is not None:
            return img.shape[1], img.shape[0]
    except:
        pass
    return 600, 400

def md_to_mp_html(md_path, token, img_dir="F:/风水/风水图片及视频"):
    """MD转公众号HTML，并上传图片替换为media_id"""
    text = Path(md_path).read_text(encoding='utf-8')
    lines = text.split('\n')
    html = []

    # 公众号样式
    html.append('<section style="padding:10px 0">')

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        if not line:
            html.append('<p style="margin:8px 0"><br></p>')
            i += 1
            continue

        # 标题
        h = re.match(r'^(#{1,3})\s+(.+)$', line)
        if h:
            level = len(h.group(1))
            content = h.group(2)
            sizes = {1: '22px', 2: '18px', 3: '16px'}
            html.append(f'<p style="font-size:{sizes[level]};font-weight:bold;color:#1a1a1a;margin:24px 0 12px;text-align:center;letter-spacing:2px">{content}</p>')
            i += 1
            continue

        # 图片 ![]()
        img_match = re.match(r'^!\[(.*?)\]\(<?([^)>]+)>?\)$', line)
        if img_match:
            alt = img_match.group(1)
            img_path = img_match.group(2).strip('<>')

            # 查找图片
            actual_path = img_path
            if not os.path.exists(actual_path):
                fname = Path(img_path).name
                for root, dirs, files in os.walk(img_dir):
                    if fname in files:
                        actual_path = os.path.join(root, fname)
                        break

            if os.path.exists(actual_path):
                try:
                    media_id, mp_url = upload_image(token, actual_path)
                    w, h = get_image_dimensions(actual_path)
                    html.append(
                        f'<p style="text-align:center;margin:16px 0">'
                        f'<img data-src="{mp_url}" alt="{alt}" '
                        f'style="max-width:100%;height:auto;border-radius:4px" '
                        f'width="{w}" height="{h}"/>'
                        f'</p>'
                    )
                    if alt:
                        html.append(f'<p style="text-align:center;color:#888;font-size:13px;margin:4px 0 16px">▲ {alt}</p>')
                except Exception as e:
                    html.append(f'<p style="color:red">[图片上传失败: {e}]</p>')
            else:
                html.append(f'<p style="color:#999">[图片未找到]</p>')

            i += 1
            continue

        # 分隔线
        if re.match(r'^[-*_]{3,}$', line):
            html.append('<p style="text-align:center;color:#ccc;margin:20px 0">———</p>')
            i += 1
            continue

        # 加粗替换
        line = re.sub(r'\*\*(.+?)\*\*', r'<strong style="color:#000">\1</strong>', line)

        html.append(f'<p style="font-size:15px;color:#3f3f3f;line-height:2;margin:6px 0;letter-spacing:1px;text-align:justify">{line}</p>')
        i += 1

    html.append('</section>')
    return '\n'.join(html)

def create_draft(token, title, content_html, thumb_media_id=""):
    """创建公众号草稿"""
    url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={token}"

    # 构建草稿文章JSON
    articles = [{
        "title": title,
        "content": content_html,
        "need_open_comment": 0,
        "only_fans_can_comment": 0,
    }]
    if thumb_media_id:
        articles[0]["thumb_media_id"] = thumb_media_id

    payload = {"articles": articles}
    req = urllib.request.Request(url,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read())

    if "media_id" not in result:
        raise RuntimeError(f"创建草稿失败: {result}")
    return result["media_id"]

def publish_draft(token, media_id):
    """发布草稿（群发）"""
    url = f"https://api.weixin.qq.com/cgi-bin/freepublish/submit?access_token={token}"
    payload = {"media_id": media_id}
    req = urllib.request.Request(url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    resp = urllib.request.urlopen(req)
    return json.loads(resp.read())

def preview_draft(token, media_id, wxname):
    """发送预览"""
    url = f"https://api.weixin.qq.com/cgi-bin/message/mass/preview?access_token={token}"
    payload = {
        "touser": wxname,
        "mpnews": {"media_id": media_id},
        "msgtype": "mpnews"
    }
    req = urllib.request.Request(url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    resp = urllib.request.urlopen(req)
    return json.loads(resp.read())

def main():
    parser = argparse.ArgumentParser(description="公众号自动发布")
    parser.add_argument("input", help="Markdown文章")
    parser.add_argument("--publish", action="store_true", help="创建草稿并群发")
    parser.add_argument("--preview", help="发送预览到指定微信号")
    parser.add_argument("--draft-only", action="store_true", help="只创建草稿不发布")
    args = parser.parse_args()

    if APPID == "你的AppID":
        print("❌ 请先填入公众号 AppID 和 AppSecret")
        print("   编辑脚本顶部的 APPID / APPSECRET 变量")
        sys.exit(1)

    print("🔑 获取access_token...")
    token = get_access_token()
    print("   ✅ 已获取")

    md_path = args.input
    title = re.sub(r'^#\s+', '', Path(md_path).read_text(encoding='utf-8').split('\n')[0])

    print(f"📝 标题: {title}")
    print("🖼️  上传图片...")

    content_html = md_to_mp_html(md_path, token)

    print("📄 创建草稿...")
    media_id = create_draft(token, title, content_html)
    print(f"   ✅ 草稿ID: {media_id}")

    if args.publish:
        print("🚀 群发中...")
        result = publish_draft(token, media_id)
        if "publish_id" in result:
            print(f"   ✅ 已发布！publish_id: {result['publish_id']}")
        else:
            print(f"   ❌ 发布失败: {result}")
    elif args.preview:
        print(f"👁️  发送预览到 {args.preview}...")
        result = preview_draft(token, media_id, args.preview)
        print(f"   结果: {result}")
    else:
        print(f"   📋 草稿已保存到公众号后台")
        print(f"   打开 https://mp.weixin.qq.com → 草稿箱 查看")

if __name__ == "__main__":
    main()
