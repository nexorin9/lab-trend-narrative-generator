# CLI 使用说明

## 基础用法

```bash
# 进入项目目录
cd lab-trend-narrative-generator

# 单患者查询
python -m src.cli --patient-id P001

# 批量 CSV 处理
python -m src.cli --csv data/sample_patient_001.csv --format html --output report.html

# 使用模拟数据（无 API Key）
python -m src.cli --patient-id P001 --mock
```

## 命令行参数

### 必需参数（互斥）

- `--patient-id <ID>`: 指定患者ID进行查询
- `--csv <path>`: 指定CSV文件路径进行批量处理

### 可选参数

- `--format <format>`: 输出格式
  - `cli`: 控制台输出（默认）
  - `json`: JSON 格式输出
  - `html`: HTML 报告文件

- `--output <path>`: 输出文件路径（当 format 为 json 或 html 时必需）

- `--mock`: 使用模拟数据模式（无需配置 API Key）

- `--config <path>`: 指定配置文件路径（默认 `config.yaml`）

### 交互模式

```bash
# 启动交互式查询
python -m src.cli --interactive

# 在交互模式中可用命令：
# > patient P001      # 查询指定患者
# > contradictions    # 查看矛盾报告
# > trends            # 查看趋势摘要
# > report            # 生成完整报告
# > quit              # 退出
```

## 输出示例

### CLI 格式

```
╔══════════════════════════════════════════════════════════════╗
║       检验报告矛盾追踪与趋势叙事生成器                        ║
╚══════════════════════════════════════════════════════════════╝

患者ID: P001
检验记录数: 12

───────────────────────────────────────────────────────────────
矛盾检测结果
───────────────────────────────────────────────────────────────
  类型              项目        描述                    严重性
───────────────────────────────────────────────────────────────
  数值矛盾          血糖        连续低血糖              高危
  时间矛盾          肝功能      报告时间早于采样        中危
───────────────────────────────────────────────────────────────

趋势摘要
───────────────────────────────────────────────────────────────
  项目      方向      变化率      记录数
───────────────────────────────────────────────────────────────
  血糖      上升      +15.5%     5
  血红蛋白  下降      -8.2%      4
───────────────────────────────────────────────────────────────
```

### JSON 格式

```json
{
  "patient_id": "P001",
  "contradictions": [...],
  "trends": [...],
  "generated_at": "2026-05-10T12:00:00"
}
```

## 配置文件

配置文件 `config.yaml` 示例：

```yaml
# 矛盾检测阈值
contradiction:
  numerical:
    change_threshold: 0.5  # 数值变化阈值（50%）
    time_window_days: 30   # 时间窗口（天）
  temporal:
    tolerance_minutes: 30  # 时间容许偏差（分钟）

# 趋势分析阈值
trend:
  std_multiplier: 2.0     # 标准差倍数（异常拐点）
  min_records: 3           # 最小记录数

# API 配置
api:
  openai_key: ${OPENAI_API_KEY}
  anthropic_key: ${ANTHROPIC_API_KEY}
  mock_mode: false

# 报告配置
report:
  output_dir: "data/reports"
  format: "html"
```

## 常见问题

### Q: 提示 "未找到患者数据"

请检查：
1. CSV 文件是否存在于 `data/` 目录
2. 患者ID是否正确
3. CSV 格式是否符合要求（需包含 `patient_id` 列）

### Q: API Key 相关错误

若未配置 API Key，可使用 `--mock` 参数进入模拟模式：

```bash
python -m src.cli --patient-id P001 --mock
```

### Q: 生成报告失败

检查输出目录是否存在且有写权限：

```bash
mkdir -p data/reports
python -m src.cli --csv data/sample.csv --format html --output data/reports/report.html
```