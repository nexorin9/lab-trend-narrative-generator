"""
CSV 数据导入器 - 导入检验历史数据
"""
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import pandas as pd
from data_models import TestRecord, TestResultSet


class CSVImporter:
    """CSV 导入器，支持批量导入和多文件合并"""

    # 常见字段映射
    FIELD_MAPPINGS = {
        'patient_id': ['PatientID', 'patient_id', 'PID', 'ID', '患者ID', 'patientid'],
        'test_code': ['TestCode', 'test_code', 'Code', 'ItemCode', '检验编码', '检验代码'],
        'test_name': ['TestName', 'test_name', 'Name', 'ItemName', '检验名称', '检验项目'],
        'result_value': ['ResultValue', 'result_value', 'Value', 'Result', '数值', '结果'],
        'unit': ['Unit', 'unit', '单位'],
        'reference_range': ['ReferenceRange', 'reference_range', 'RefRange', '参考范围', '正常范围'],
        'is_abnormal': ['IsAbnormal', 'is_abnormal', 'Abnormal', '异常'],
        'abnormal_flag': ['AbnormalFlag', 'abnormal_flag', 'Flag', '标志'],
        'sample_time': ['SampleTime', 'sample_time', 'SamplingTime', '采样时间', '采集时间'],
        'report_time': ['ReportTime', 'report_time', 'ReportDate', '报告时间', '报告日期'],
        'order_index': ['OrderIndex', 'order_index', 'Seq', 'OrderNo', '顺序'],
    }

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def _detect_field_mapping(self, df: pd.DataFrame) -> Dict[str, str]:
        """自动检测字段映射"""
        mapping = {}
        df_columns_lower = {col.lower(): col for col in df.columns}

        for standard_field, variations in self.FIELD_MAPPINGS.items():
            for var in variations:
                if var.lower() in df_columns_lower:
                    mapping[standard_field] = df_columns_lower[var.lower()]
                    break
        return mapping

    def _parse_abnormal(self, value: Any) -> bool:
        """解析异常标志"""
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            value_lower = value.lower().strip()
            if value_lower in ['true', 't', 'yes', 'y', '1', '异常', '是']:
                return True
            if value_lower in ['false', 'f', 'no', 'n', '0', '正常', '否']:
                return False
        return False

    def _parse_abnormal_flag(self, value: Any) -> Optional[str]:
        """解析异常标志符号"""
        if value is None:
            return None
        value_str = str(value).strip()
        if not value_str:
            return None
        return value_str

    def _standardize_datetime(self, value: Any) -> datetime:
        """标准化日期时间"""
        if isinstance(value, datetime):
            return value

        if isinstance(value, str):
            value = value.strip()
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d %H:%M',
                '%Y-%m-%d',
                '%Y/%m/%d %H:%M:%S',
                '%Y/%m/%d',
                '%Y%m%d %H:%M:%S',
                '%Y%m%d',
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue

            # 尝试时间戳
            try:
                ts = float(value)
                if ts > 1e12:  # 毫秒级时间戳
                    ts = ts / 1000
                return datetime.fromtimestamp(ts)
            except ValueError:
                pass

        raise ValueError(f"无法解析日期时间: {value}")

    def import_file(self, file_path: str, patient_id: Optional[str] = None) -> TestResultSet:
        """导入单个 CSV 文件"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        self.errors = []
        self.warnings = []

        # 读取 CSV
        try:
            df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
        except Exception as e:
            raise ValueError(f"CSV 读取失败: {e}")

        if df.empty:
            raise ValueError("CSV 文件为空")

        # 检测字段映射
        mapping = self._detect_field_mapping(df)

        # 验证必需字段
        required_fields = ['patient_id', 'test_code', 'result_value', 'sample_time']
        missing_fields = [f for f in required_fields if f not in mapping]
        if missing_fields:
            raise ValueError(f"缺少必需字段: {missing_fields}，请检查 CSV 列名")

        # 导入记录
        records = []
        for idx, row in df.iterrows():
            try:
                # 获取字段值
                pid = row[mapping['patient_id']]
                if patient_id and pid != patient_id:
                    continue

                # 处理日期时间
                sample_time = self._standardize_datetime(row[mapping['sample_time']])
                report_time = self._standardize_datetime(
                    row.get(mapping.get('report_time', ''), sample_time)
                )

                # 构建记录
                record_data = {
                    'patient_id': pid,
                    'test_code': row[mapping['test_code']],
                    'test_name': row.get(mapping.get('test_name', ''), ''),
                    'result_value': self._parse_value(row[mapping['result_value']]),
                    'unit': row.get(mapping.get('unit', ''), ''),
                    'reference_range': row.get(mapping.get('reference_range', ''), ''),
                    'is_abnormal': self._parse_abnormal(row.get(mapping.get('is_abnormal', ''), False)),
                    'abnormal_flag': self._parse_abnormal_flag(row.get(mapping.get('abnormal_flag', ''))),
                    'sample_time': sample_time,
                    'report_time': report_time,
                    'order_index': self._parse_value(row.get(mapping.get('order_index', ''), idx)),
                }

                record = TestRecord(**record_data)
                records.append(record)

            except Exception as e:
                self.errors.append(f"行 {idx + 1} 解析失败: {e}")
                continue

        if not records:
            if self.errors:
                raise ValueError(f"导入失败: {'; '.join(self.errors[:3])}")
            raise ValueError("未找到有效记录")

        # 创建结果集
        result_set = TestResultSet(patient_id=records[0].patient_id)
        for record in records:
            result_set.add_record(record)

        return result_set

    def _parse_value(self, value: Any) -> float:
        """解析数值"""
        if pd.isna(value) or value == '':
            return 0.0
        if isinstance(value, (int, float)):
            return float(value)
        value_str = str(value).strip()
        # 去除常见符号
        for char in ['<', '>', '≤', '≥', '≈']:
            if char in value_str:
                value_str = value_str.replace(char, '').strip()
        try:
            return float(value_str)
        except ValueError:
            return 0.0

    def import_multiple(self, file_paths: List[str], merge: bool = True) -> List[TestResultSet]:
        """导入多个 CSV 文件"""
        results = []
        for path in file_paths:
            try:
                result = self.import_file(path)
                if merge:
                    if results:
                        # 合并到第一个结果集
                        for record in result.records:
                            results[0].add_record(record)
                    else:
                        results.append(result)
                else:
                    results.append(result)
            except Exception as e:
                self.warnings.append(f"文件 {path} 导入失败: {e}")
                continue

        if not results:
            raise ValueError(f"所有文件导入失败: {'; '.join(self.warnings)}")

        return results


def create_sample_csv():
    """创建示例 CSV 数据"""
    import os
    output_dir = 'data'
    os.makedirs(output_dir, exist_ok=True)

    sample_data = [
        ['PatientID', 'TestCode', 'TestName', 'ResultValue', 'Unit', 'ReferenceRange', 'IsAbnormal', 'SampleTime', 'ReportTime'],
        ['P001', 'GLU', '血糖', '5.5', 'mmol/L', '3.9-6.1', 'False', '2024-01-01 08:00:00', '2024-01-01 10:00:00'],
        ['P001', 'GLU', '血糖', '6.8', 'mmol/L', '3.9-6.1', 'True', '2024-01-03 08:00:00', '2024-01-03 10:00:00'],
        ['P001', 'GLU', '血糖', '7.2', 'mmol/L', '3.9-6.1', 'True', '2024-01-05 08:00:00', '2024-01-05 10:00:00'],
        ['P001', 'HbA1c', '糖化血红蛋白', '6.5', '%', '4.0-6.0', 'True', '2024-01-05 08:00:00', '2024-01-05 10:30:00'],
        ['P001', 'CHOL', '胆固醇', '4.8', 'mmol/L', '3.1-5.7', 'False', '2024-01-01 08:00:00', '2024-01-01 10:00:00'],
        ['P001', 'CHOL', '胆固醇', '5.2', 'mmol/L', '3.1-5.7', 'False', '2024-01-05 08:00:00', '2024-01-05 10:00:00'],
    ]

    csv_path = os.path.join(output_dir, 'sample_test_records.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerows(sample_data)

    print(f"示例数据已创建: {csv_path}")
    return csv_path


if __name__ == '__main__':
    # 创建示例数据
    csv_path = create_sample_csv()

    # 测试导入
    importer = CSVImporter()
    result = importer.import_file(csv_path)
    print(f"导入成功: 患者 {result.patient_id}, 共 {result.record_count} 条记录")
    print(f"检验项目: {result.test_codes}")