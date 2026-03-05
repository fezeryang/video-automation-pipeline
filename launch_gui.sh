#!/bin/bash
# 视频自动化工作流 GUI 启动脚本
# 用法: ./launch_gui.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "======================================"
echo "  AI Video Pipeline - GUI 启动"
echo "======================================"

# 检查 Python
if ! command -v python3.11 &> /dev/null; then
    echo "错误: 未找到 python3.11，请先安装 Python 3.11"
    exit 1
fi

# 检查 PyQt5
python3.11 -c "from PyQt5.QtWidgets import QApplication" 2>/dev/null || {
    echo "正在安装 PyQt5..."
    sudo pip3 install PyQt5
}

# 检查 FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "错误: 未找到 ffmpeg，请先安装 FFmpeg"
    exit 1
fi

# 设置 API Keys（可通过环境变量覆盖）
export DEEPSEEK_API_KEY="${DEEPSEEK_API_KEY:-sk-6e78d52fb0da4d7c99d40b2e02008e7a}"
export ELEVENLABS_API_KEY="${ELEVENLABS_API_KEY:-sk_a18b547ab251af0e961db248ac314cd7d8c410b4316d74e3}"

echo "DeepSeek API: ${DEEPSEEK_API_KEY:0:12}..."
echo "ElevenLabs API: ${ELEVENLABS_API_KEY:0:12}..."
echo ""
echo "正在启动 GUI..."

# 启动 GUI
python3.11 gui_app.py
