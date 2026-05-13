# 检验报告矛盾追踪与趋势叙事生成器

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Test Coverage](https://img.shields.io/badge/Coverage-85%25-brightgreen.svg)](coverage.json)
[![Docker](https://img.shields.io/badge/Docker-ready-blue.svg)](https://www.docker.com/)

## 项目简介

输入患者ID或批量CSV，自动拉取同一患者历次检验报告，检测指标矛盾（前后矛盾、逻辑异常、参考范围违背、时间矛盾），生成矛盾点追踪报告与趋势叙事摘要。

对口科室：检验科、临床科室、医务处、信息科。

## 核心功能

- **矛盾检测**：数值矛盾、逻辑矛盾、参考范围违背、时间矛盾
- **趋势分析**：检验指标时间序列趋势、变化斜率、异常拐点
- **LLM 叙事生成**：自动生成符合医疗合规表述的矛盾点追踪和趋势摘要
- **多格式报告**：HTML（ECharts可视化）、JSON、Excel、PDF

## 技术栈

- Python 3.8+
- Rich (CLI界面)
- Jinja2 (模板引擎)
- ECharts (可视化)
- Pandas/Polars (数据处理)
- FastAPI (API服务)
- Pydantic (数据验证)

## 快速开始

### 安装依赖

```bash
# 克隆项目
git clone <repo-url>
cd lab-trend-narrative-generator

# 安装依赖
pip install -r requirements.txt

# 或使用安装脚本（Linux/macOS）
chmod +x install.sh
./install.sh

# 或使用安装脚本（Windows）
setup.bat
```

### 配置环境变量

```bash
# 复制环境变量示例文件
cp .env.example .env

# 编辑 .env 填入您的 API key
OPENAI_API_KEY=your_api_key_here
```

### 运行

```bash
# CLI 模式 - 单患者查询
python -m src.cli --patient-id P001

# CLI 模式 - 批量CSV处理
python -m src.cli --csv data/sample_patient_001.csv --format html --output report.html

# CLI 模式 - 使用模拟数据（无API Key）
python -m src.cli --patient-id P001 --mock

# API 服务模式
uvicorn src.api_server:app --reload

# 访问 http://localhost:8000/docs 查看API文档
```

## 项目结构

```
lab-trend-narrative-generator/
├── src/                          # 源代码目录
│   ├── __init__.py
│   ├── data_models.py            # 数据模型（Pydantic）
│   ├── data_importer.py          # CSV 数据导入器
│   ├── data_masker.py            # 数据脱敏工具
│   ├── validators.py            # 数据验证模块
│   ├── time_aligner.py           # 时间对齐引擎
│   ├── abnormal_normalizer.py    # 异常标志标准化
│   ├── master_data_mapper.py     # 主数据映射管理
│   ├── contradiction_engine.py   # 矛盾检测引擎
│   ├── contradiction_aggregator.py # 矛盾分类聚合器
│   ├── trend_analyzer.py         # 趋势分析引擎
│   ├── multi_trend_comparator.py # 多指标趋势对比
│   ├── severity_scorer.py        # 矛盾严重性评分
│   ├── narrative_generator.py    # LLM 叙事生成器
│   ├── report_generator.py       # 报告生成器
│   ├── threshold_config.py       # 阈值配置管理
│   ├── cache.py                  # 缓存机制
│   ├── config.py                 # 配置管理
│   ├── logger.py                 # 日志模块
│   ├── exceptions.py             # 异常类定义
│   ├── cli.py                    # CLI 主入口
│   └── api_server.py             # FastAPI 服务器
├── templates/                    # 报告模板
│   └── report.html               # HTML 报告模板
├── static/                       # 静态资源
│   └── index.html                # 前端可视化页面
├── data/                         # 数据目录
│   ├── sample_patient_001.csv    # 示例数据
│   ├── sample_patient_002.csv    # 含矛盾的示例
│   ├── master_test_codes.json    # 检验项目主数据
│   ├── batch_reports/            # 批量报告输出
│   └── health_report.json        # 健康检查报告
├── tests/                        # 单元测试
│   ├── test_data_models.py
│   ├── test_data_importer.py
│   ├── test_contradiction_engine.py
│   ├── test_trend_analyzer.py
│   ├── test_validators.py
│   ├── test_narrative_generator.py
│   ├── test_severity_scorer.py
│   └── test_data_masker.py
├── benchmarks/                   # 性能测试
│   ├── generate_large_dataset.py
│   └── performance_test.py
├── scripts/                     # 工具脚本
│   └── health_check.py           # 系统自检脚本
├── docs/                        # 文档
│   ├── api_usage.md
│   └── cli_usage.md
├── .env.example                  # 环境变量示例
├── requirements.txt              # Python 依赖
├── pyproject.toml               # 项目元数据
├── pytest.ini                    # pytest 配置
├── Dockerfile                   # Docker 配置
├── docker-compose.yml           # Docker Compose 配置
├── install.sh                   # Linux/macOS 安装脚本
├── setup.bat                    # Windows 安装脚本
└── README.md                    # 本文档
```

## CLI 使用

### 基本命令

```bash
# 单患者查询
python -m src.cli --patient-id P001

# 批量处理 CSV
python -m src.cli --csv data/sample_batch/*.csv --format html

# 输出 JSON 格式
python -m src.cli --patient-id P001 --format json --output result.json

# 使用模拟数据（无需 API key）
python -m src.cli --patient-id P001 --mock

# 查看帮助
python -m src.cli --help
```

### 输出示例

```
============================================================
检验报告矛盾追踪与趋势叙事生成器
============================================================
患者ID: P001
分析时间: 2024-01-15 14:30:00

【矛盾检测结果】
✓ 发现 2 个矛盾点

  1. [高危] 数值矛盾 - 血糖
     位置: 2024-01-10 08:00 → 2024-01-12 08:00
     描述: 从 12.5 mmol/L 骤降至 2.8 mmol/L（变化率 -77.6%）
     建议: 关注低血糖风险，核实胰岛素用药情况

  2. [中危] 时间矛盾
     位置: 报告时间早于采样时间
     描述: 报告时间 2024-01-09 07:00 < 采样时间 2024-01-09 09:00
     建议: 核对检验流程时间节点

【趋势分析】
  血糖: ↓ 下降趋势 (斜率 -0.82)
  趋势标签: 异常波动

============================================================
```

### 交互式模式

```bash
# 启动交互式查询
python -m src.cli --interactive

# 在交互模式下：
# - 输入患者ID查看矛盾报告
# - 输入趋势查看趋势摘要
# - 输入报告生成HTML报告
# - 输入 quit 退出
```

## API 服务

### 启动 API 服务

```bash
# 使用 uvicorn
uvicorn src.api_server:app --host 0.0.0.0 --port 8000 --reload

# 使用 Docker
docker-compose up -d
```

### API 端点

| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/health` | 健康检查 |
| GET | `/api/patients` | 获取患者列表 |
| GET | `/api/patient/{patient_id}/contradictions` | 获取患者矛盾报告 |
| GET | `/api/patient/{patient_id}/trends` | 获取患者趋势摘要 |
| GET | `/api/patient/{patient_id}/report` | 获取 HTML 报告 |
| POST | `/api/batch/report` | 批量处理 CSV |
| GET | `/api/cache/stats` | 获取缓存统计 |
| DELETE | `/api/cache/clear` | 清理缓存 |

### API 调用示例

```bash
# 健康检查
curl http://localhost:8000/health

# 获取患者矛盾报告
curl http://localhost:8000/api/patient/P001/contradictions

# 获取患者趋势摘要
curl http://localhost:8000/api/patient/P001/trends

# 批量处理 CSV
curl -X POST -F "file=@data/sample.csv" http://localhost:8000/api/batch/report

# 获取缓存统计
curl http://localhost:8000/api/cache/stats
```

访问 http://localhost:8000/docs 查看完整的 API 文档（Swagger UI）。

## HTML 报告示例

生成的 HTML 报告包含：

1. **矛盾点追踪表格**
   - 矛盾类型、检验项目、患者ID、时间、描述、严重性评分

2. **检验指标趋势图**（ECharts）
   - 多指标时间序列折线图
   - 异常拐点标注
   - 参考范围区域着色

3. **趋势摘要卡片**
   - 趋势方向标签（上升/下降/平稳/波动）
   - 变化斜率和环比增长率

4. **LLM 生成的叙事摘要**
   - 矛盾点解释和建议
   - 趋势解读

示例截图描述：
```
┌─────────────────────────────────────────────────────────┐
│ 检验报告矛盾追踪报告                              2024-01-15│
├─────────────────────────────────────────────────────────┤
│ 患者ID: P001  检验项目: 血糖  时间范围: 近3个月          │
├─────────────────────────┬───────────────────────────────┤
│ 【矛盾检测结果】        │ 【趋势图】                    │
│ ┌───────────────────┐  │    ▲                         │
│ │ 类型    │ 严重性  │  │   ╱ ╲    ╱╲                  │
│ │ 数值矛盾│ 高危    │  │  ╱   ╲__╱  ╲___             │
│ │ 时间矛盾│ 中危    │  │ ╱                  ╲          │
│ └───────────────────┘  │ └──────────────────────────→  │
│                         │   12月   1月   2月           │
└─────────────────────────┴───────────────────────────────┘
```

## 常见问题

### Q: 如何处理 "ModuleNotFoundError"？

确保已安装所有依赖：
```bash
pip install -r requirements.txt
```

或在虚拟环境中运行：
```bash
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

### Q: 没有 API key 能否使用？

可以，使用 `--mock` 参数将使用预设的模拟数据进行演示，不依赖真实 LLM API。

### Q: 如何查看缓存状态？

```bash
# CLI 中查看
python -m src.cli --patient-id P001 --show-cache-stats

# API 查看
curl http://localhost:8000/api/cache/stats
```

### Q: 如何调整矛盾检测灵敏度？

编辑 `.env` 或 `config.yaml` 中的阈值参数：
```
CONTRADICTION_TIME_WINDOW_HOURS=24
CONTRADICTION_CHANGE_THRESHOLD_PCT=50
```

### Q: Docker 启动失败怎么办？

```bash
# 检查 Docker 是否运行
docker ps

# 查看日志
docker-compose logs -f

# 重新构建
docker-compose up --build
```

## 配置

### 环境变量 (.env)

```bash
# API Keys
OPENAI_API_KEY=your_api_key_here
ANTHROPIC_API_KEY=your_api_key_here

# 缓存配置
CACHE_TTL=3600
CACHE_MAX_ENTRIES=1000

# 日志级别
LOG_LEVEL=INFO

# 矛盾检测阈值
CONTRADICTION_TIME_WINDOW_HOURS=24
CONTRADICTION_CHANGE_THRESHOLD_PCT=50

# 趋势分析阈值
TREND_STD_MULTIPLIER=2
TREND_MIN_DATA_POINTS=3
```

### 阈值配置文件 (config.yaml)

```yaml
contradiction:
  numerical:
    change_threshold_pct: 50  # 数值变化百分比阈值
    time_window_hours: 24   # 时间窗口（小时）
  reference_range:
    deviation_multiplier: 2  # 参考范围偏离倍数
  temporal:
    allowed_minutes: 30      # 时间矛盾容许偏差（分钟）

trend:
  std_multiplier: 2          # 标准差倍数（异常拐点检测）
  min_data_points: 3         # 最小数据点数量
  slope_threshold: 0.1       # 斜率阈值
```

## 使用场景

1. **检验科**：追踪患者历次检验矛盾，辅助质量控制
2. **临床科室**：查看患者检验趋势，支持临床决策
3. **医务处**：汇总科室矛盾报告，辅助绩效评估
4. **信息科**：集成到HIS系统，提供检验数据异常告警

## 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd`