"""
通义万相文生视频脚本
使用 Aliyun DashScope API 生成视频
支持: wan-aigc-video (文生视频), wan-aigc-video-img2video (图生视频)
"""
import json, time, base64, os, sys
import urllib.request, urllib.error

def get_dashscope_key():
    """从 .env 读取 DASHSCOPE_API_KEY"""
    env_files = [
        "C:/Users/P15/AppData/Local/hermes/profiles/fengshui/.env",
        "C:/Users/P15/AppData/Local/hermes/profiles/analyst/.env",
        "C:/Users/P15/AppData/Local/hermes/.env",
    ]
    for ef in env_files:
        if os.path.exists(ef):
            with open(ef) as f:
                for line in f:
                    if "DASHSCOPE_API_KEY" in line and not line.strip().startswith("#"):
                        key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if key:
                            return key
    return os.environ.get("DASHSCOPE_API_KEY", "")

def submit_video_task(prompt, image_path=None, size="1280x720", duration=5):
    """
    提交视频生成任务
    prompt: 视频描述文本
    image_path: 参考图片路径（可选，图生视频模式）
    size: 视频尺寸
    duration: 视频时长(秒)
    返回: task_id
    """
    key = get_dashscope_key()
    if not key:
        raise ValueError("DASHSCOPE_API_KEY 未配置")
    
    model = "wan-aigc-video-img2video" if image_path else "wan-aigc-video"
    
    # 构建请求
    params = {
        "model": model,
        "input": {
            "prompt": prompt,
        },
        "parameters": {
            "size": size,
            "duration": duration,
        }
    }
    
    # 如果提供了图片，添加图生视频参数
    if image_path:
        with open(image_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()
        params["input"]["img"] = f"data:image/png;base64,{img_b64}"
    
    req = urllib.request.Request(
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/video/generation",
        data=json.dumps(params).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}"
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read())
            task_id = result.get("output", {}).get("task_id", "")
            print(f"✅ 任务提交成功: {task_id}")
            print(f"   模型: {model}")
            print(f"   Prompt: {prompt[:50]}...")
            return task_id
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"❌ HTTP {e.code}: {body[:200]}")
        return None
    except Exception as e:
        print(f"❌ 提交失败: {e}")
        return None

def query_task(task_id, max_wait=600, interval=15):
    """
    轮询任务状态
    task_id: 任务ID
    max_wait: 最大等待秒数
    interval: 轮询间隔秒数
    返回: 视频URL或None
    """
    key = get_dashscope_key()
    
    data = json.dumps({
        "model": "",
        "input": {"task_id": task_id}
    }).encode()
    
    waited = 0
    while waited < max_wait:
        req = urllib.request.Request(
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/video/generation",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}"
            },
            method="PUT"  # 查询用 PUT
        )
        
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
                status = result.get("output", {}).get("task_status", "")
                print(f"  状态: {status}, 已等待 {waited}s")
                
                if status == "SUCCESS":
                    video_url = result.get("output", {}).get("video_url", "")
                    print(f"✅ 视频生成完成!")
                    print(f"   视频URL: {video_url}")
                    return video_url
                elif status == "FAILED":
                    error_msg = result.get("output", {}).get("message", "未知错误")
                    print(f"❌ 生成失败: {error_msg}")
                    return None
                elif status in ("PENDING", "RUNNING"):
                    time.sleep(interval)
                    waited += interval
                else:
                    print(f"  未知状态: {status}")
                    time.sleep(interval)
                    waited += interval
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print("  任务不存在或已被清理")
                return None
            print(f"  HTTP {e.code}, 重试...")
            time.sleep(interval)
            waited += interval
        except Exception as e:
            print(f"  查询异常: {e}, 重试...")
            time.sleep(interval)
            waited += interval
    
    print("❌ 等待超时")
    return None

def download_video(url, output_path):
    """下载视频文件"""
    print(f"正在下载视频...")
    try:
        urllib.request.urlretrieve(url, output_path)
        size = os.path.getsize(output_path)
        print(f"✅ 视频已保存: {output_path} ({size/1024/1024:.1f}MB)")
        return True
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python tongyi_video.py <prompt> [图片路径]")
        print("示例: python tongyi_video.py '桂林阳朔山水风光,无人机航拍'")
        sys.exit(1)
    
    prompt = sys.argv[1]
    img_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # 提交任务
    task_id = submit_video_task(prompt, img_path)
    if not task_id:
        sys.exit(1)
    
    # 等待结果
    video_url = query_task(task_id)
    if not video_url:
        sys.exit(1)
    
    # 下载
    output = f"E:/课程/待发布/video_{task_id[:8]}.mp4"
    download_video(video_url, output)
