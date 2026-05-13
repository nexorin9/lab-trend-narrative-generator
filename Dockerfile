# 检验报告矛盾追踪与趋势叙事生成器
# Docker 构建文件

FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖（用于 PDF 生成等）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p logs data output

# 暴露端口
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# 默认启动命令
CMD ["python", "-m", "src.api_server"]