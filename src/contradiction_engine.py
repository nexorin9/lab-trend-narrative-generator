"""
矛盾检测引擎 - 检测四类矛盾：数值矛盾、逻辑矛盾、参考范围违背、时间矛盾
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Dict, Optional, Tuple
from data_models import TestRecord, TestResultSet
from exceptions import ContradictionDetectionError


class ContradictionType(str, Enum):
    """矛盾类型枚举"""
    NUMERICAL = "numerical"           # 数值矛盾
    LOGICAL = "logical"               # 逻辑矛盾
    REFERENCE_RANGE = "reference_range" # 参考范围违背
    TEMPORAL = "temporal"             # 时间矛盾


class SeverityLevel(str, Enum):
    """严重性等级"""
    HIGH = "high"      # 高危
    MEDIUM = "medium"  # 中危
    LOW = "low"        # 低危
    INFO = "info"      # 提示


@dataclass
class Contradiction:
    """矛盾点"""
    contradiction_type: ContradictionType
    test_code: str
    test_name: str
    description: str
    severity: SeverityLevel
    confidence: float  # 0.0 - 1.0
    records_involved: List[str]  # 涉及的记录索引
    suggestion: str = ""  # 建议

    def to_dict(self) -> Dict:
        return {
            'type': self.contradiction_type.value,
            'test_code': self.test_code,
            'test_name': self.test_name,
            'description': self.description,
            'severity': self.severity.value,
            'confidence': self.confidence,
            'records_involved': self.records_involved,
            'suggestion': self.suggestion,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Contradiction':
        """从字典创建 Contradiction 对象"""
        return cls(
            contradiction_type=ContradictionType(data.get('type', 'numerical')),
            test_code=data.get('test_code', ''),
            test_name=data.get('test_name', ''),
            description=data.get('description', ''),
            severity=SeverityLevel(data.get('severity', 'medium')),
            confidence=data.get('confidence', 0.5),
            records_involved=data.get('records_involved', []),
            suggestion=data.get('suggestion', ''),
        )


class NumericalContradictionDetector:
    """数值矛盾检测器 - 检测同一指标数值前后矛盾"""

    # 糖尿病患者常见矛盾模式（血糖异常高+连续低血糖）
    DIABETES_GLUCOSE_LOW_THRESHOLD = 3.9
    DIABETES_GLUCOSE_HIGH_THRESHOLD = 11.0  # 随机血糖

    def __init__(self, change_threshold_pct: float = 0.5, time_window_hours: int = 24):
        """
        Args:
            change_threshold_pct: 变化阈值百分比（50%）
            time_window_hours: 时间窗口（小时）
        """
        self.change_threshold_pct = change_threshold_pct
        self.time_window_hours = time_window_hours

    def detect(self, result_set: TestResultSet, test_code: str) -> List[Contradiction]:
        """检测数值矛盾"""
        contradictions = []
        records = result_set.get_records_by_code(test_code)

        if len(records) < 2:
            return contradictions

        # 按时间排序
        sorted_records = sorted(records, key=lambda r: r.sample_time)

        for i in range(len(sorted_records) - 1):
            curr = sorted_records[i]
            next_rec = sorted_records[i + 1]

            # 检查时间间隔
            time_diff = (next_rec.sample_time - curr.sample_time).total_seconds() / 3600
            if time_diff > self.time_window_hours:
                continue

            # 检测急剧变化
            if curr.result_value != 0:
                change_pct = abs(next_rec.result_value - curr.result_value) / curr.result_value

                # 情况1：糖尿病患者血糖先高后异常低（可能记录错误或治疗过度）
                if test_code.upper() in ['GLU', '血糖'] and curr.is_abnormal and next_rec.is_abnormal:
                    if curr.result_value > self.DIABETES_GLUCOSE_HIGH_THRESHOLD and next_rec.result_value < self.DIABETES_GLUCOSE_LOW_THRESHOLD:
                        contradictions.append(Contradiction(
                            contradiction_type=ContradictionType.NUMERICAL,
                            test_code=test_code,
                            test_name=curr.test_name,
                            description=f"血糖值从 {curr.result_value} mmol/L 急剧下降至 {next_rec.result_value} mmol/L，变化率 {change_pct*100:.1f}%，存在记录矛盾",
                            severity=SeverityLevel.HIGH,
                            confidence=0.85,
                            records_involved=[str(i), str(i+1)],
                            suggestion="建议核实检验记录，确认是否存在采样或录入错误"
                        ))

                # 情况2：一般性数值剧烈波动
                if change_pct > self.change_threshold_pct:
                    contradictions.append(Contradiction(
                        contradiction_type=ContradictionType.NUMERICAL,
                        test_code=test_code,
                        test_name=curr.test_name,
                        description=f"检验结果在 {time_diff:.1f} 小时内变化率超过 {self.change_threshold_pct*100:.0f}%：{curr.result_value} → {next_rec.result_value}",
                        severity=SeverityLevel.MEDIUM,
                        confidence=0.7,
                        records_involved=[str(i), str(i+1)],
                        suggestion="建议关注是否存在检验误差或病情变化"
                    ))

        return contradictions


class LogicalContradictionDetector:
    """逻辑矛盾检测器 - 检测逻辑异常"""

    # 逻辑矛盾规则：(检验结果 -> 预期医嘱/行为)
    LOGICAL_RULES = {
        # 血培养阳性但未开抗生素（需要更复杂的上下文，这里简化处理）
        ('BC', '血培养'): ['抗生素', '抗菌药物'],
        # 抗菌药物管理相关
    }

    def detect(self, result_set: TestResultSet) -> List[Contradiction]:
        """检测逻辑矛盾"""
        contradictions = []

        # 示例逻辑：如果有血培养阳性记录，但没有对应的处理
        # 注意：这里需要更完整的上下文数据，实际项目中需要结合医嘱数据
        # 此处仅作演示结构

        return contradictions


class ReferenceRangeViolationDetector:
    """参考范围违背检测器"""

    def __init__(self, deviation_threshold: float = 2.0):
        """
        Args:
            deviation_threshold: 偏离倍数（超出参考范围多少倍标准差）
        """
        self.deviation_threshold = deviation_threshold

    def detect(self, result_set: TestResultSet) -> List[Contradiction]:
        """检测参考范围违背"""
        contradictions = []
        records = result_set.get_sorted_records()

        for i, record in enumerate(records):
            # 检查是否有参考范围
            if not record.reference_range:
                continue

            # 解析参考范围
            ref_range = self._parse_reference_range(record.reference_range)
            if not ref_range:
                continue

            lower, upper = ref_range

            # 检测低于下限但无低值标志，或高于上限但无高值标志
            if record.result_value < lower and not record.is_abnormal:
                contradictions.append(Contradiction(
                    contradiction_type=ContradictionType.REFERENCE_RANGE,
                    test_code=record.test_code,
                    test_name=record.test_name,
                    description=f"结果值 {record.result_value} 低于参考范围下限 {lower}，但未标记为异常",
                    severity=SeverityLevel.MEDIUM,
                    confidence=0.75,
                    records_involved=[str(i)],
                    suggestion="建议检查异常标志与参考范围是否匹配"
                ))

            if record.result_value > upper and not record.is_abnormal:
                contradictions.append(Contradiction(
                    contradiction_type=ContradictionType.REFERENCE_RANGE,
                    test_code=record.test_code,
                    test_name=record.test_name,
                    description=f"结果值 {record.result_value} 高于参考范围上限 {upper}，但未标记为异常",
                    severity=SeverityLevel.MEDIUM,
                    confidence=0.75,
                    records_involved=[str(i)],
                    suggestion="建议检查异常标志与参考范围是否匹配"
                ))

        return contradictions

    def _parse_reference_range(self, ref_range_str: str) -> Optional[Tuple[float, float]]:
        """解析参考范围字符串"""
        import re
        # 常见格式：3.9-6.1, <6.1, >3.9, 3.9~6.1
        patterns = [
            r'([\d.]+)\s*[-~至]\s*([\d.]+)',  # 3.9-6.1
            r'<\s*([\d.]+)',                  # <6.1
            r'>\s*([\d.]+)',                  # >3.9
            r'≤\s*([\d.]+)',                  # ≤6.1
            r'≥\s*([\d.]+)',                  # ≥3.9
        ]

        for pattern in patterns:
            match = re.search(pattern, ref_range_str)
            if match:
                groups = match.groups()
                if len(groups) == 2:
                    try:
                        return (float(groups[0]), float(groups[1]))
                    except ValueError:
                        pass
                elif len(groups) == 1:
                    try:
                        val = float(groups[0])
                        if '<' in pattern or '≤' in pattern:
                            return (float('-inf'), val)
                        else:
                            return (val, float('inf'))
                    except ValueError:
                        pass

        return None


class TemporalContradictionDetector:
    """时间矛盾检测器"""

    def __init__(self, max_advance_minutes: int = 0, max_delay_hours: int = 48):
        """
        Args:
            max_advance_minutes: 报告时间早于采样时间的最大容许分钟数（默认0，即不允许报告时间早于采样时间）
            max_delay_hours: 采样到报告的最大容许小时数
        """
        self.max_advance_minutes = max_advance_minutes
        self.max_delay_hours = max_delay_hours

    def detect(self, result_set: TestResultSet) -> List[Contradiction]:
        """检测时间矛盾"""
        contradictions = []
        records = result_set.get_sorted_records()

        for i, record in enumerate(records):
            # 检查报告时间早于采样时间
            if record.report_time < record.sample_time:
                advance = (record.sample_time - record.report_time).total_seconds() / 60
                if advance > self.max_advance_minutes:
                    contradictions.append(Contradiction(
                        contradiction_type=ContradictionType.TEMPORAL,
                        test_code=record.test_code,
                        test_name=record.test_name,
                        description=f"报告时间早于采样时间 {advance:.0f} 分钟",
                        severity=SeverityLevel.MEDIUM,
                        confidence=0.9,
                        records_involved=[str(i)],
                        suggestion="建议核实采样时间与报告时间的记录"
                    ))

            # 检查采样到报告时间过长
            delay = (record.report_time - record.sample_time).total_seconds() / 3600
            if delay > self.max_delay_hours:
                contradictions.append(Contradiction(
                    contradiction_type=ContradictionType.TEMPORAL,
                    test_code=record.test_code,
                    test_name=record.test_name,
                    description=f"采样到报告时间间隔 {delay:.1f} 小时，超过合理范围",
                    severity=SeverityLevel.LOW,
                    confidence=0.6,
                    records_involved=[str(i)],
                    suggestion="建议检查检验流程是否正常"
                ))

        return contradictions


class ContradictionEngine:
    """矛盾检测引擎主类"""

    def __init__(self, config: Optional[Dict] = None):
        """
        Args:
            config: 配置字典
        """
        config = config or {}

        # 初始化各检测器
        self.numerical_detector = NumericalContradictionDetector(
            change_threshold_pct=config.get('change_threshold_pct', 0.5),
            time_window_hours=config.get('time_window_hours', 24)
        )

        self.logical_detector = LogicalContradictionDetector()

        self.reference_detector = ReferenceRangeViolationDetector(
            deviation_threshold=config.get('deviation_threshold', 2.0)
        )

        self.temporal_detector = TemporalContradictionDetector(
            max_advance_minutes=config.get('max_advance_minutes', 0),
            max_delay_hours=config.get('max_delay_hours', 48)
        )

    def detect_all(self, result_set: TestResultSet) -> List[Contradiction]:
        """检测所有类型的矛盾"""
        try:
            all_contradictions = []

            # 数值矛盾（按每个检验项目检测）
            for test_code in result_set.test_codes:
                contradictions = self.numerical_detector.detect(result_set, test_code)
                all_contradictions.extend(contradictions)

            # 逻辑矛盾
            all_contradictions.extend(self.logical_detector.detect(result_set))

            # 参考范围违背
            all_contradictions.extend(self.reference_detector.detect(result_set))

            # 时间矛盾
            all_contradictions.extend(self.temporal_detector.detect(result_set))

            return all_contradictions
        except Exception as e:
            raise ContradictionDetectionError(
                message="矛盾检测过程发生错误",
                detail=str(e)
            )

    def detect_by_type(self, result_set: TestResultSet, contradiction_type: ContradictionType) -> List[Contradiction]:
        """按类型检测矛盾"""
        if contradiction_type == ContradictionType.NUMERICAL:
            contradictions = []
            for test_code in result_set.test_codes:
                contradictions.extend(self.numerical_detector.detect(result_set, test_code))
            return contradictions
        elif contradiction_type == ContradictionType.LOGICAL:
            return self.logical_detector.detect(result_set)
        elif contradiction_type == ContradictionType.REFERENCE_RANGE:
            return self.reference_detector.detect(result_set)
        elif contradiction_type == ContradictionType.TEMPORAL:
            return self.temporal_detector.detect(result_set)
        return []


if __name__ == '__main__':
    # 测试矛盾检测
    from datetime import datetime
    from data_models import TestRecord, TestResultSet

    # 创建测试数据（包含矛盾）
    result_set = TestResultSet(patient_id='P001')

    # 正常记录
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=5.5, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=False,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    ))

    # 异常高值
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=12.5, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 2, 8, 0),
        report_time=datetime(2024, 1, 2, 10, 0),
        order_index=2
    ))

    # 异常低值（数值矛盾：治疗过度？）
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=2.8, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 2, 14, 0),  # 6小时后
        report_time=datetime(2024, 1, 2, 16, 0),
        order_index=3
    ))

    # 时间矛盾：报告时间早于采样时间
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='CHOL', test_name='胆固醇',
        result_value=5.0, unit='mmol/L', reference_range='3.1-5.7',
        is_abnormal=False,
        sample_time=datetime(2024, 1, 3, 10, 0),
        report_time=datetime(2024, 1, 3, 8, 0),  # 时间矛盾
        order_index=4
    ))

    # 运行检测
    engine = ContradictionEngine()
    contradictions = engine.detect_all(result_set)

    print(f"检测到 {len(contradictions)} 个矛盾点：")
    for c in contradictions:
        print(f"  [{c.severity.value}] {c.test_name} ({c.contradiction_type.value}): {c.description}")