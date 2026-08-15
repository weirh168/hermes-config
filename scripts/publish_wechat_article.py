#!/usr/bin/env python3
"""公众号素材库发布脚本（锁定版）
- 上传图片 → 创建草稿 → 作者统一为「荣浩」
- 用法: python3 publish_wechat_article.py
"""
import json, subprocess, sys, os

APPID = "wxaf5466e6dca57389"
SECRET = "37786d099c73ee70b1c0d0d8653a6f26"

def get_token():
    r = subprocess.run(
        f'curl -s "https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APPID}&secret={SECRET}"',
        shell=True, capture_output=True, text=True, timeout=15
    )
    d = json.loads(r.stdout)
    token = d.get("access_token", "")
    if not token:
        print(f"❌ token获取失败: {d}")
        sys.exit(1)
    return token

def upload_image(token, img_path):
    """上传图片到微信，返回图片URL"""
    r = subprocess.run(
        f'curl -s -F "media=@{img_path}" "https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={token}"',
        shell=True, capture_output=True, text=True, timeout=30
    )
    d = json.loads(r.stdout)
    url = d.get("url", "")
    if not url:
        print(f"❌ 图片上传失败: {img_path} → {d}")
        return None
    return url

def upload_thumb(token, img_path):
    """上传封面图，返回media_id"""
    r = subprocess.run(
        f'curl -s -F "media=@{img_path}" "https://api.weixin.qq.com/cgi-bin/material/add_material?access_token={token}&type=thumb"',
        shell=True, capture_output=True, text=True, timeout=30
    )
    d = json.loads(r.stdout)
    mid = d.get("media_id", "")
    if not mid:
        print(f"❌ 封面上传失败: {d}")
        return None
    return mid

def publish_draft(token, title, content, digest, thumb_id, img_urls):
    """发布到素材库草稿箱"""
    payload = {
        "articles": [{
            "title": title,
            "author": "荣浩",
            "content": content,
            "digest": digest,
            "content_source_url": "",
            "thumb_media_id": thumb_id,
            "need_open_comment": 1,
            "only_fans_can_comment": 0
        }]
    }
    
    payload_json = json.dumps(payload, ensure_ascii=False)
    cmd = f'curl -s -X POST "https://api.weixin.qq.com/cgi-bin/draft/add?access_token={token}" -H "Content-Type: application/json" -d @-'
    proc = subprocess.run(cmd, shell=True, input=payload_json, capture_output=True, text=True, timeout=15)
    result = json.loads(proc.stdout)
    
    if result.get("media_id"):
        print(f"\n✅ 草稿已发布到素材库！")
        print(f"   媒体ID: {result['media_id']}")
        print(f"   去公众号后台「草稿箱」查看并群发")
        return result["media_id"]
    else:
        print(f"❌ 发布失败: {result}")
        return None

def img_tag(url, alt=""):
    return f'<p><img src="{url}" alt="{alt}"/></p>'

def p(text):
    return f"<p>{text}</p>"

# === 示例用法 ===
if __name__ == "__main__":
    print("公众号素材库发布工具")
    print("=" * 40)
    print()
    print("用法: 在Python中导入使用")
    print("  from publish_wechat_article import *")
    print()
    print("步骤:")
    print("  1. token = get_token()")
    print("  2. img_urls = [upload_image(token, path) for path in img_paths]")
    print("  3. thumb_id = upload_thumb(token, cover_path)")
    print("  4. content = p('段落1') + img_tag(img_urls[0]) + p('段落2')")
    print("  5. publish_draft(token, title, content, digest, thumb_id, img_urls)")
