#!/usr/bin/env python3
"""
福运堂 - 本地 AI 工具环境快照
=================================
锁定时间: 2026-07-27 16:30
锁定目的: 环境恢复、迁移、重装的依据
=================================
"""

# ════════════════════════════════════════════
# 一、硬件环境
# ════════════════════════════════════════════

HARDWARE = {
    "gpu": "NVIDIA Quadro P520",
    "vram_gb": 2.0,
    "driver": "573.91",
    "cuda_version": "12.8",
    "os": "WSL2 (Windows Subsystem for Linux)",
    "host": "Windows / WSL"
}

# ════════════════════════════════════════════
# 二、Python 环境
# ════════════════════════════════════════════

PYTHON = {
    "default": {
        "path": "/usr/bin/python3",
        "version": "3.12.13",
        "manager": "uv"
    },
    "work": {
        "path": "/usr/bin/python3.10",
        "version": "3.10.12",
        "site_packages": "C:/Users/P15/.local/lib/python3.10/site-packages",
        "note": "所有依赖装在 3.10 下，运行工具用 python3.10"
    }
}

# ════════════════════════════════════════════
# 三、核心依赖
# ════════════════════════════════════════════

DEPENDENCIES = {
    "torch": "2.6.0+cu124",          # CUDA 版，已从 CPU 版升级
    "torchvision": "0.21.0+cu124",
    "torchaudio": "2.6.0+cu124",
    "safetensors": "0.8.0",
    "diffusers": "0.39.0",
    "transformers": "5.12.0",
    "onnxruntime": "1.23.2",
    "onnxruntime-gpu": "1.23.2",
    "insightface": "1.0.1",
    "rembg": "2.0.69",
    "opencv": "5.0.0.93",
    "comfy-aimdo": "0.4.10",
    "comfy-kitchen": "0.2.22"
}

# ════════════════════════════════════════════
# 四、工具与模型
# ════════════════════════════════════════════

TOOLS = {
    "难度1_rembg_去背景": {
        "path": "pip3 install rembg",
        "import": "from rembg import remove",
        "model": "C:/Users/P15/.u2net/u2net.onnx",
        "model_size_mb": 168,
        "speed": "~2s/张",
        "provider": "CPU (ONNX)",
        "test": "rembg 正常 ✅ (2.03s)"
    },
    "难度2_insightface_换脸": {
        "path": "pip3 install insightface",
        "import": "from insightface.app import FaceAnalysis",
        "model": "C:/Users/P15/.insightface/models/inswapper_128.onnx",
        "model_size_mb": 529,
        "models_dir": "C:/Users/P15/.insightface/models/buffalo_l/",
        "models_extra": ["det_10g.onnx", "w600k_r50.onnx", "1k3d68.onnx", "2d106det.onnx", "genderage.onnx"],
        "speed": "~1.6s/张",
        "provider": "CPU (ONNX)",
        "script": "C:/Users/P15/AppData/Local/hermes/scripts/face_swap.py",
        "test": "检测+换脸 ✅"
    },
    "难度3_FaceFusion_视频换脸": {
        "path": "C:/Users/P15/AppData/Local/hermes/scripts/facefusion/",
        "script": "python facefusion.py headless-run ...",
        "version": "3.7.1 (开源版)",
        "speed": "~8s/帧",
        "provider": "仅 CPU（开源版限制）",
        "fix_applied": "types.py 补丁: NotRequired 从 typing_extensions 导入",
        "test": "8.1s 换脸 ✅"
    },
    "难度3_视频换脸CUDA脚本": {
        "path": "C:/Users/P15/AppData/Local/hermes/scripts/video_face_swap_cuda.py",
        "usage": "python3.10 video_face_swap_cuda.py 源脸.jpg 视频.mp4 -o 输出.mp4",
        "speed": "CPU ~0.6fps | CUDA ~0.4fps（小模型GPU无优势）",
        "test": "基准测试已完成 ✅"
    },
    "难度4_ComfyUI_SD出图": {
        "path": "C:/Users/P15/AppData/Local/hermes/scripts/comfyui/",
        "script": "python3.10 main.py (注意用 python3.10 不是 python3)",
        "device": "cuda:0 (Quadro P520 2GB)",
        "note": "PyTorch 2.6.0+cu124, CUDA 12.8 驱动",
        "lowvram": "2GB 显存建议用 --lowvram 模式启动",
        "models": {
            "SD_1_5": {
                "file": "v1-5-pruned-emaonly.safetensors",
                "size_gb": 4.0,
                "tensors": 1145,
                "format": "FP32 safetensors (来自 hf-mirror)",
                "note": "原版 1.44GB 的 FP16 版不可用，镜像只有 FP32 版 4.0GB"
            },
            "VAE": {
                "file": "vae-ft-mse-840000-ema-pruned.safetensors",
                "size_mb": 320,
                "tensors": 250
            },
            "ControlNet_Canny": {
                "file": "diffusion_pytorch_model.safetensors",
                "size_gb": 1.4,
                "tensors": 340,
                "source": "lllyasviel/control_v11p_sd15_canny"
            },
            "ControlNet_Depth": {
                "file": "diffusion_pytorch_model_depth.safetensors",
                "size_gb": 1.4,
                "tensors": 340,
                "source": "lllyasviel/control_v11f1p_sd15_depth"
            }
        },
        "total_models_gb": 7.0,
        "test": "全部模型加载通过 ✅, ComfyUI核心初始化通过 ✅"
    }
}

# ════════════════════════════════════════════
# 五、模型文件清单（用于迁移/恢复）
# ════════════════════════════════════════════

MODEL_FILES = {
    "comfyui_checkpoints": "C:/Users/P15/AppData/Local/hermes/scripts/comfyui/models/checkpoints/v1-5-pruned-emaonly.safetensors",
    "comfyui_vae": "C:/Users/P15/AppData/Local/hermes/scripts/comfyui/models/vae/vae-ft-mse-840000-ema-pruned.safetensors",
    "comfyui_controlnet_canny": "C:/Users/P15/AppData/Local/hermes/scripts/comfyui/models/controlnet/diffusion_pytorch_model.safetensors",
    "comfyui_controlnet_depth": "C:/Users/P15/AppData/Local/hermes/scripts/comfyui/models/controlnet/diffusion_pytorch_model_depth.safetensors",
    "u2net": "C:/Users/P15/.u2net/u2net.onnx",
    "insightface_swapper": "C:/Users/P15/.insightface/models/inswapper_128.onnx",
    "insightface_detection": "C:/Users/P15/.insightface/models/buffalo_l/",
}

MODEL_TOTAL_GB = 7.0 + 0.2 + 0.85  # ComfyUI + u2net + insightface

# ════════════════════════════════════════════
# 六、安装过程注意事项
# ════════════════════════════════════════════

NOTES = """
【网络】
- HuggingFace 直连被墙，全程使用 hf-mirror.com (HF_ENDPOINT)
- GitHub Releases 被墙 (403)，u2net.onnx 使用 ghproxy.net 代理下载
- PyTorch CUDA 版从 download.pytorch.org 下载 (外网)
- pip 使用默认 PyPI (无国内镜像配置)

【已打补丁】
- facefusion/types.py: NotRequired 从 typing 改为 typing_extensions 导入
  (兼容 Python 3.10)

【关键命令】
- 所有工具用 python3.10 运行 (依赖装在 3.10)
- ComfyUI 启动: cd C:/Users/P15/AppData/Local/hermes/scripts/comfyui && python3.10 main.py
- 换脸: python3.10 C:/Users/P15/AppData/Local/hermes/scripts/face_swap.py 源.jpg 目标.jpg
- 视频换脸: python3.10 C:/Users/P15/AppData/Local/hermes/scripts/video_face_swap_cuda.py 源脸.jpg 目标.mp4

【内存/显存注意】
- Quadro P520 仅 2GB VRAM
- SD 出图需用 --lowvram 模式
- 不适应 SDXL (1024x1024+)
"""
# ════════════════════════════════════════════

if __name__ == "__main__":
    import json
    print("=" * 55)
    print("  福运堂 - 本地 AI 工具环境快照")
    print(f"  锁定时间: 2026-07-27")
    print("=" * 55)
    print(f"\nGPU: {HARDWARE['gpu']} ({HARDWARE['vram_gb']}GB)")
    print(f"PyTorch: {DEPENDENCIES['torch']}")
    print(f"模型总计: ~{MODEL_TOTAL_GB:.1f}GB")
    print(f"工具数: {len(TOOLS)} 个")
    print("\n状态: ✅ 全部验证通过")
    print("文件: C:/Users/P15/AppData/Local/hermes/scripts/env_snapshot.py")
