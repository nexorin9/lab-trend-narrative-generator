#!/bin/bash
# Lab Trend Narrative Generator 安装脚本 (Linux/macOS)

set -e  # 遇到错误立即退出

echo "=========================================="
echo "检验报告矛盾追踪与趋势叙事生成器"
echo "安装脚本"
echo "=========================================="

# 检查 Python 版本
echo "[1/5] 检查 Python 版本..."
python3 --version || { echo "错误: 需要 Python 3.8+"; exit 1; }

# 创建虚拟环境
echo "[2/5] 创建虚拟环境..."
if [ -d "venv" ]; then
    echo "虚拟环境已存在，跳过创建"
else
    python3 -m venv venv
    echo "虚拟环境创建完成"
fi

# 激活虚拟环境
echo "[3/5] 激活虚拟环境..."
source venv/bin/activate

# 升级 pip
echo "[4/5] 升级 pip..."
pip install --upgrade pip

# 安装依赖
echo "[5/5] 安装 Python 依赖..."
pip install -r requirements.txt

echo ""
echo "=========================================="
echo "安装完成！"
echo "=========================================="
echo ""
echo "下一步:"
echo "  1. 复制 .env.example 为 .env 并配置 API key"
echo "  2. 运行 python -m src.cli --help 查看 CLI 使用方法"
echo "  3. 运行 python -m src.api_server 启动 API 服务器"
echo ""
echo "或直接运行: source venv/bin/activate && python -m src.cli --help"
echo "=========================================="