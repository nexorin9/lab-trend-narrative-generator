# API 调用示例

## 基础信息

- **Base URL**: `http://localhost:8000`
- **API 文档**: `http://localhost:8000/docs` (Swagger UI)
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

## 认证

当前版本暂无需认证，生产环境建议添加 API Key 认证。

## 端点列表

### 健康检查

```bash
GET /health
```

**响应示例**:
```json
{
  "status": "healthy",
  "timestamp": "2026-05-10T12:00:00",
  "service": "lab-trend-narrative-generator-api"
}
```

### 获取患者列表

```bash
GET /api/patients
```

**响应示例**:
```json
{
  "count": 2,
  "patient_ids": ["P001", "P002"]
}
```

### 获取患者矛盾报告

```bash
GET /api/patient/{patient_id}/contradictions
```

**参数**:
- `patient_id` (路径参数): 患者ID

**响应示例**:
```json
{
  "patient_id": "P001",
  "count": 2,
  "contradictions": [
    {
      "type": "numerical",
      "test_code": "GLU",
      "test_name": "血糖",
      "description": "血糖值前后矛盾",
      "confidence": 0.85,
      "narrative": "建议关注患者血糖变化趋势"
    }
  ]
}
```

### 获取患者趋势摘要

```bash
GET /api/patient/{patient_id}/trends
```

**参数**:
- `patient_id` (路径参数): 患者ID

**响应示例**:
```json
{
  "patient_id": "P001",
  "count": 3,
  "trends": [
    {
      "test_code": "GLU",
      "test_name": "血糖",
      "direction": "rising",
      "change_rate": 15.5,
      "record_count": 5,
      "description": "血糖呈上升趋势",
      "inflexion_points": [
        {"time": "2026-05-01T10:00:00", "value": 8.5}
      ]
    }
  ]
}
```

### 获取患者完整 HTML 报告

```bash
GET /api/patient/{patient_id}/report
```

**参数**:
- `patient_id` (路径参数): 患者ID

**响应示例**:
```json
{
  "patient_id": "P001",
  "report": "<html>...</html>",
  "contradiction_count": 2,
  "trend_count": 3
}
```

### 批量处理 CSV 文件

```bash
POST /api/batch/report?output_dir=data/batch_reports
Content-Type: multipart/form-data

csv_file: <file>
```

**响应示例**:
```json
{
  "status": "success",
  "report_paths": ["data/batch_reports/report_sample.csv.html"],
  "total_processed": 1
}
```

## Python 调用示例

```python
import requests

BASE_URL = "http://localhost:8000"

# 健康检查
response = requests.get(f"{BASE_URL}/health")
print(response.json())

# 获取患者矛盾报告
response = requests.get(f"{BASE_URL}/api/patient/P001/contradictions")
print(response.json())

# 获取患者趋势摘要
response = requests.get(f"{BASE_URL}/api/patient/P001/trends")
print(response.json())

# 批量处理
with open("data/sample.csv", "rb") as f:
    response = requests.post(
        f"{BASE_URL}/api/batch/report",
        files={"csv_file": f},
        data={"output_dir": "data/batch_reports"}
    )
print(response.json())
```

## cURL 调用示例

```bash
# 健康检查
curl http://localhost:8000/health

# 获取患者矛盾报告
curl http://localhost:8000/api/patient/P001/contradictions

# 获取患者趋势摘要
curl http://localhost:8000/api/patient/P001/trends

# 批量处理 CSV
curl -X POST "http://localhost:8000/api/batch/report" \
  -F "csv_file=@data/sample.csv" \
  -F "output_dir=data/batch_reports"
```

## 错误响应

错误响应格式:
```json
{
  "detail": "错误描述信息"
}
```

常见错误码:
- `404`: 患者不存在
- `500`: 服务器内部错误