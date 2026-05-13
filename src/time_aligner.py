"""
时间对齐引擎 - 处理检验记录的时间对齐
"""
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any, Tuple
from collections import defaultdict

from data_models import TestRecord, TestResultSet


class AlignedTestRecord:
    """包装检验记录，附加时间对齐元数据"""

    def __init__(self, record: TestRecord, temporal_warning: Optional[str] = None):
        self.record = record
        self.temporal_warning = temporal_warning

    @property
    def patient_id(self) -> str:
        return self.record.patient_id

    @property
    def test_code(self) -> str:
        return self.record.test_code

    @property
    def test_name(self) -> str:
        return self.record.test_name

    @property
    def result_value(self) -> float:
        return self.record.result_value

    @property
    def unit(self) -> str:
        return self.record.unit

    @property
    def reference_range(self) -> str:
        return self.record.reference_range

    @property
    def is_abnormal(self) -> bool:
        return self.record.is_abnormal

    @property
    def abnormal_flag(self) -> Optional[str]:
        return self.record.abnormal_flag

    @property
    def sample_time(self) -> datetime:
        return self.record.sample_time

    @property
    def report_time(self) -> datetime:
        return self.record.report_time

    @property
    def order_index(self) -> int:
        return self.record.order_index

    def to_dict(self) -> Dict[str, Any]:
        d = self.record.to_dict()
        if self.temporal_warning:
            d['temporal_warning'] = self.temporal_warning
        return d


class TimeAligner:
    """检验记录时间对齐处理器"""

    def __init__(self, timezone_offset: Optional[int] = None):
        """
        初始化时间对齐器

        Args:
            timezone_offset: 时区偏移小时数（如 8 表示北京时间 UTC+8）
        """
        self.timezone_offset = timezone_offset

    def standardize_datetime(self, dt: Any) -> datetime:
        """
        标准化时间格式

        支持格式：
        - YYYY-MM-DD HH:mm:ss
        - YYYY-MM-DD HH:mm
        - YYYY-MM-DD
        - YYYY/MM/Dd HH:mm:ss
        - YYYY/MM/DD
        - YYYY%m%d %H:%M:%S
        - Unix timestamp
        - ISO8601
        """
        if isinstance(dt, datetime):
            dt = self._apply_timezone(dt)
            return dt

        if isinstance(dt, str):
            dt_str = dt.strip()
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d %H:%M',
                '%Y-%m-%d',
                '%Y/%m/%d %H:%M:%S',
                '%Y/%m/%d %H:%M',
                '%Y/%m/%d',
                '%Y%m%d %H:%M:%S',
                '%Y%m%d',
            ]
            for fmt in formats:
                try:
                    result = datetime.strptime(dt_str, fmt)
                    return self._apply_timezone(result)
                except ValueError:
                    continue

            # 尝试 Unix timestamp
            try:
                ts = float(dt_str)
                result = datetime.fromtimestamp(ts, tz=timezone.utc)
                return self._apply_timezone(result)
            except (ValueError, OSError):
                pass

            # 尝试 ISO8601
            try:
                result = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                return self._apply_timezone(result)
            except ValueError:
                pass

        raise ValueError(f"无法解析日期时间: {dt}")

    def _apply_timezone(self, dt: datetime) -> datetime:
        """应用时区偏移"""
        if dt.tzinfo is None and self.timezone_offset is not None:
            dt = dt.replace(tzinfo=timezone(timedelta(hours=self.timezone_offset)))
        return dt

    def validate_temporal_order(self, record: TestRecord) -> Tuple[bool, Optional[str]]:
        """
        验证采样时间和报告时间的时序关系

        Returns:
            (is_valid, error_message)
        """
        # 报告时间应该 >= 采样时间
        if record.report_time < record.sample_time:
            delta = (record.sample_time - record.report_time).total_seconds()
            return False, f"报告时间早于采样时间 {delta:.0f} 秒"

        # 如果采样时间和报告时间完全相同，给出警告（可能是数据问题）
        if record.report_time == record.sample_time:
            return True, "警告：采样时间与报告时间相同"

        return True, None

    def align_to_patient_timeline(
        self,
        records: List[TestRecord]
    ) -> List[AlignedTestRecord]:
        """
        将检验记录按时间排序生成时间线

        Args:
            records: 检验记录列表

        Returns:
            包装后的时间线记录列表（含序号和时间矛盾警告）
        """
        if not records:
            return []

        # 标准化所有记录的时间
        aligned_records = []
        for record in records:
            try:
                # 标准化时间
                aligned_record = TestRecord(
                    patient_id=record.patient_id,
                    test_code=record.test_code,
                    test_name=record.test_name,
                    result_value=record.result_value,
                    unit=record.unit,
                    reference_range=record.reference_range,
                    is_abnormal=record.is_abnormal,
                    abnormal_flag=record.abnormal_flag,
                    sample_time=self.standardize_datetime(record.sample_time),
                    report_time=self.standardize_datetime(record.report_time),
                    order_index=0,  # 暂时设为0，稍后会重新编号
                )

                # 验证时序
                is_valid, msg = self.validate_temporal_order(aligned_record)
                temporal_warning = msg if not is_valid else None

                aligned_records.append(AlignedTestRecord(aligned_record, temporal_warning))
            except Exception as e:
                # 无法解析的记录，创建包装对象并记录错误
                error_record = TestRecord(
                    patient_id=record.patient_id,
                    test_code=record.test_code,
                    test_name=record.test_name,
                    result_value=record.result_value,
                    unit=record.unit,
                    reference_range=record.reference_range,
                    is_abnormal=record.is_abnormal,
                    abnormal_flag=record.abnormal_flag,
                    sample_time=record.sample_time,
                    report_time=record.report_time,
                    order_index=0,
                )
                aligned_records.append(AlignedTestRecord(error_record, f"时间解析错误: {str(e)}"))

        # 按采样时间排序
        aligned_records.sort(key=lambda x: x.sample_time)

        # 重新编号
        for i, aligned_record in enumerate(aligned_records):
            aligned_record.record.order_index = i + 1

        return aligned_records

    def build_timeline_data(
        self,
        result_set: TestResultSet
    ) -> Dict[str, Any]:
        """
        构建患者检验时间线数据

        Returns:
            包含时间线各维度的数据字典
        """
        aligned_records = self.align_to_patient_timeline(result_set.records)

        # 按检验项目分组的时间线
        by_test_code = defaultdict(list)
        for aligned_rec in aligned_records:
            by_test_code[aligned_rec.test_code].append(aligned_rec.record)

        # 时间范围
        sample_times = [r.sample_time for r in aligned_records]
        report_times = [r.report_time for r in aligned_records]

        timeline_data = {
            'patient_id': result_set.patient_id,
            'total_records': len(aligned_records),
            'first_sample_time': min(sample_times) if sample_times else None,
            'last_sample_time': max(sample_times) if sample_times else None,
            'time_span_days': (
                (max(sample_times) - min(sample_times)).days
                if len(sample_times) > 1 else 0
            ),
            'records_by_test_code': {
                code: len(recs) for code, recs in by_test_code.items()
            },
            'aligned_records': aligned_records,
            'temporal_warnings': [
                r.temporal_warning
                for r in aligned_records
                if r.temporal_warning
            ],
        }

        return timeline_data

    def detect_time_gaps(
        self,
        aligned_records: List[AlignedTestRecord],
        threshold_hours: float = 24.0
    ) -> List[Dict[str, Any]]:
        """
        检测时间间隙

        Args:
            aligned_records: 已排序的时间线记录
            threshold_hours: 间隙阈值（小时）

        Returns:
            间隙列表
        """
        if len(aligned_records) < 2:
            return []

        gaps = []
        for i in range(1, len(aligned_records)):
            prev_record = aligned_records[i - 1]
            curr_record = aligned_records[i]

            time_diff = (curr_record.sample_time - prev_record.sample_time).total_seconds() / 3600

            if time_diff > threshold_hours:
                gaps.append({
                    'from_record_index': prev_record.order_index,
                    'to_record_index': curr_record.order_index,
                    'from_time': prev_record.sample_time.isoformat(),
                    'to_time': curr_record.sample_time.isoformat(),
                    'gap_hours': time_diff,
                    'test_codes': f"{prev_record.test_code} -> {curr_record.test_code}",
                })

        return gaps

    def format_timeline_summary(
        self,
        timeline_data: Dict[str, Any]
    ) -> str:
        """
        格式化时间线摘要为可读字符串

        Returns:
            时间线摘要描述
        """
        summary_parts = []

        summary_parts.append(f"患者 {timeline_data['patient_id']} 的检验时间线：")
        summary_parts.append(f"  - 共 {timeline_data['total_records']} 条记录")

        if timeline_data['first_sample_time']:
            summary_parts.append(
                f"  - 首次采样：{timeline_data['first_sample_time'].strftime('%Y-%m-%d %H:%M')}"
            )
        if timeline_data['last_sample_time']:
            summary_parts.append(
                f"  - 最近采样：{timeline_data['last_sample_time'].strftime('%Y-%m-%d %H:%M')}"
            )

        if timeline_data['time_span_days'] > 0:
            summary_parts.append(f"  - 时间跨度：{timeline_data['time_span_days']} 天")

        summary_parts.append(f"  - 涉及检验项目：{len(timeline_data['records_by_test_code'])} 种")

        if timeline_data['temporal_warnings']:
            summary_parts.append(f"  - 时间矛盾警告：{len(timeline_data['temporal_warnings'])} 处")

        return "\n".join(summary_parts)