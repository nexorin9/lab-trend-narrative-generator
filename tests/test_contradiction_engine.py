"""测试矛盾检测引擎模块"""
import sys
sys.path.insert(0, 'src')

from datetime import datetime
from data_models import TestRecord, TestResultSet
from contradiction_engine import (
    ContradictionEngine,
    NumericalContradictionDetector,
    ReferenceRangeViolationDetector,
    TemporalContradictionDetector,
    ContradictionType,
    SeverityLevel
)


def test_numerical_contradiction_detector():
    """测试数值矛盾检测"""
    detector = NumericalContradictionDetector(
        change_threshold_pct=0.5,
        time_window_hours=24
    )

    # 创建测试数据：血糖先高后低（数值矛盾）
    result_set = TestResultSet(patient_id='P001')
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=12.5, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    ))
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=2.8, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 1, 14, 0),  # 6小时后
        report_time=datetime(2024, 1, 1, 16, 0),
        order_index=2
    ))

    contradictions = detector.detect(result_set, 'GLU')
    assert len(contradictions) > 0, "应检测到数值矛盾"
    assert contradictions[0].contradiction_type == ContradictionType.NUMERICAL
    print(f"✓ 数值矛盾检测 - 检测到 {len(contradictions)} 个矛盾")


def test_reference_range_violation_detector():
    """测试参考范围违背检测"""
    detector = ReferenceRangeViolationDetector()

    # 创建测试数据：值超出范围但未标记异常
    result_set = TestResultSet(patient_id='P001')
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=10.0, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=False,  # 异常但未标记
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    ))

    contradictions = detector.detect(result_set)
    assert len(contradictions) > 0, "应检测到参考范围违背"
    assert contradictions[0].contradiction_type == ContradictionType.REFERENCE_RANGE
    print(f"✓ 参考范围违背检测 - 检测到 {len(contradictions)} 个矛盾")


def test_temporal_contradiction_detector():
    """测试时间矛盾检测"""
    detector = TemporalContradictionDetector()

    # 创建测试数据：报告时间早于采样时间
    result_set = TestResultSet(patient_id='P001')
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='CHOL', test_name='胆固醇',
        result_value=5.0, unit='mmol/L', reference_range='3.1-5.7',
        is_abnormal=False,
        sample_time=datetime(2024, 1, 1, 10, 0),
        report_time=datetime(2024, 1, 1, 8, 0),  # 时间矛盾
        order_index=1
    ))

    contradictions = detector.detect(result_set)
    assert len(contradictions) > 0, "应检测到时间矛盾"
    assert contradictions[0].contradiction_type == ContradictionType.TEMPORAL
    print(f"✓ 时间矛盾检测 - 检测到 {len(contradictions)} 个矛盾")


def test_contradiction_engine_detect_all():
    """测试矛盾检测引擎"""
    engine = ContradictionEngine()

    # 创建测试数据
    result_set = TestResultSet(patient_id='P001')
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=12.5, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    ))
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=2.8, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 1, 14, 0),
        report_time=datetime(2024, 1, 1, 16, 0),
        order_index=2
    ))
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='CHOL', test_name='胆固醇',
        result_value=5.0, unit='mmol/L', reference_range='3.1-5.7',
        is_abnormal=False,
        sample_time=datetime(2024, 1, 2, 10, 0),
        report_time=datetime(2024, 1, 2, 8, 0),  # 时间矛盾
        order_index=3
    ))

    contradictions = engine.detect_all(result_set)
    assert len(contradictions) > 0, "应检测到矛盾"

    # 按类型统计
    type_counts = {}
    for c in contradictions:
        type_counts[c.contradiction_type.value] = type_counts.get(c.contradiction_type.value, 0) + 1

    print(f"✓ 矛盾检测引擎 - 检测到 {len(contradictions)} 个矛盾")
    for t, count in type_counts.items():
        print(f"  - {t}: {count}")


def test_contradiction_to_dict():
    """测试矛盾转字典"""
    result_set = TestResultSet(patient_id='P001')
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=12.5, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    ))
    result_set.add_record(TestRecord(
        patient_id='P001', test_code='GLU', test_name='血糖',
        result_value=2.8, unit='mmol/L', reference_range='3.9-6.1',
        is_abnormal=True,
        sample_time=datetime(2024, 1, 1, 14, 0),
        report_time=datetime(2024, 1, 1, 16, 0),
        order_index=2
    ))

    engine = ContradictionEngine()
    contradictions = engine.detect_all(result_set)

    if contradictions:
        d = contradictions[0].to_dict()
        assert 'type' in d
        assert 'test_code' in d
        assert 'description' in d
        assert 'severity' in d
        print("✓ 矛盾转字典正常")


if __name__ == "__main__":
    print("运行矛盾检测引擎测试...")
    test_numerical_contradiction_detector()
    test_reference_range_violation_detector()
    test_temporal_contradiction_detector()
    test_contradiction_engine_detect_all()
    test_contradiction_to_dict()
    print("\n所有测试通过！")