"""
数据模型模块 - 定义检验记录数据结构
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
import pandas as pd


class AbnormalLevel(str, Enum):
    """异常等级枚举"""
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    HIGHHIGH = "HIGHHIGH"
    LOW = "LOW"
    LOWLOW = "LOWLOW"
    UNKNOWN = "UNKNOWN"


class TestRecord(BaseModel):
    """检验记录数据模型"""
    patient_id: str = Field(..., description="患者ID")
    test_code: str = Field(..., description="检验项目编码")
    test_name: str = Field(..., description="检验项目名称")
    result_value: float = Field(..., description="检验结果值")
    unit: str = Field(default="", description="单位")
    reference_range: str = Field(default="", description="参考范围")
    is_abnormal: bool = Field(default=False, description="是否异常")
    abnormal_flag: Optional[str] = Field(default=None, description="异常标志（H/L/↑/↓等）")
    sample_time: datetime = Field(..., description="采样时间")
    report_time: datetime = Field(..., description="报告时间")
    order_index: int = Field(default=0, description="医嘱顺序号")

    @field_validator('result_value', mode='before')
    @classmethod
    def parse_result_value(cls, v: Any) -> float:
        """解析结果值，支持字符串数字"""
        if isinstance(v, str):
            v = v.strip()
            # 处理特殊值
            if v in ['<', '>', '≤', '≥', '阳性', '阴性', '+', '-', '']:
                return 0.0
            # 去除单位后缀
            for char in ['<', '>', '≤', '≥']:
                if char in v:
                    v = v.replace(char, '').strip()
            try:
                return float(v)
            except ValueError:
                return 0.0
        return float(v)

    @field_validator('sample_time', 'report_time', mode='before')
    @classmethod
    def parse_datetime(cls, v: Any) -> datetime:
        """解析日期时间，支持多种格式"""
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            v = v.strip()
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
                    return datetime.strptime(v, fmt)
                except ValueError:
                    continue
            # 尝试时间戳
            try:
                return datetime.fromtimestamp(int(v))
            except ValueError:
                pass
        raise ValueError(f"无法解析日期时间: {v}")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'patient_id': self.patient_id,
            'test_code': self.test_code,
            'test_name': self.test_name,
            'result_value': self.result_value,
            'unit': self.unit,
            'reference_range': self.reference_range,
            'is_abnormal': self.is_abnormal,
            'abnormal_flag': self.abnormal_flag,
            'sample_time': self.sample_time.isoformat(),
            'report_time': self.report_time.isoformat(),
            'order_index': self.order_index,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestRecord':
        """从字典创建"""
        # 处理日期时间字段
        if 'sample_time' in data and isinstance(data['sample_time'], str):
            data['sample_time'] = datetime.fromisoformat(data['sample_time'])
        if 'report_time' in data and isinstance(data['report_time'], str):
            data['report_time'] = datetime.fromisoformat(data['report_time'])
        return cls(**data)

    @classmethod
    def from_df_row(cls, row: pd.Series) -> 'TestRecord':
        """从 pandas Series 创建"""
        return cls(
            patient_id=str(row.get('PatientID', row.get('patient_id', ''))),
            test_code=str(row.get('TestCode', row.get('test_code', ''))),
            test_name=str(row.get('TestName', row.get('test_name', ''))),
            result_value=float(row.get('ResultValue', row.get('result_value', 0))),
            unit=str(row.get('Unit', row.get('unit', ''))),
            reference_range=str(row.get('ReferenceRange', row.get('reference_range', ''))),
            is_abnormal=bool(row.get('IsAbnormal', row.get('is_abnormal', False))),
            abnormal_flag=row.get('AbnormalFlag', row.get('abnormal_flag')),
            sample_time=row.get('SampleTime', row.get('sample_time')),
            report_time=row.get('ReportTime', row.get('report_time')),
            order_index=int(row.get('OrderIndex', row.get('order_index', 0))),
        )


class TestResultSet(BaseModel):
    """检验结果集（包含患者ID和检验记录列表）"""
    patient_id: str = Field(..., description="患者ID")
    records: List[TestRecord] = Field(default_factory=list, description="检验记录列表")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")

    def add_record(self, record: TestRecord) -> None:
        """添加检验记录"""
        self.records.append(record)

    def get_records_by_code(self, test_code: str) -> List[TestRecord]:
        """按检验项目编码筛选"""
        return [r for r in self.records if r.test_code == test_code]

    def get_sorted_records(self) -> List[TestRecord]:
        """按采样时间排序"""
        return sorted(self.records, key=lambda r: r.sample_time)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'patient_id': self.patient_id,
            'records': [r.to_dict() for r in self.records],
            'metadata': self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestResultSet':
        """从字典创建"""
        records = [TestRecord.from_dict(r) for r in data.get('records', [])]
        return cls(
            patient_id=data['patient_id'],
            records=records,
            metadata=data.get('metadata', {}),
        )

    @property
    def record_count(self) -> int:
        """记录数量"""
        return len(self.records)

    @property
    def test_codes(self) -> List[str]:
        """获取所有检验项目编码（去重）"""
        return list(set(r.test_code for r in self.records))