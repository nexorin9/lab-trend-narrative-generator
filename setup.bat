@echo off
REM Lab Trend Narrative Generator 安装脚本 (Windows)

echo ==========================================
echo 检验报告矛盾追踪与趋势叙事生成器
echo 安装脚本
echo ==========================================

REM 检查 Python 版本
echo [1/5] 检查 Python 版本...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 需要 Python 3.8+
    exit /b 1
)
python --version

REM 创建虚拟环境
echo [2/5] 创建虚拟环境...
if exist "venv" (
    echo 虚拟环境已存在，跳过创建
) else (
    python -m venv venv
    echo 虚拟环境创建完成
)

REM 激活虚拟环境并安装依赖
echo [3/5] 激活虚拟环境并安装依赖...
call venv\Scripts\activate.bat

REM 升级 pip
echo [4/5] 升级 pip...
python -m pip install --upgrade pip

REM 安装依赖
echo [5/5] 安装 Python 依赖...
pip install -r requirements.txt

echo.
echo ==========================================
echo 安装完成！
echo ==========================================
echo.
echo 下一步:
echo   1. 复制 .env.example 为 .env 并配置 API key
echo   2. 运行 python -m src.cli --help 查看 CLI 使用方法
echo   3. 运行 python -m src.api_server 启动 API 服务器
echo.
echo 或直接运行: venv\Scripts\activate.bat && python -m src.cli --help
echo ==========================================

pause