"""测试趋势分析引擎模块"""
import sys
sys.path.insert(0, 'src')

from datetime import datetime, timedelta
from data_models import TestRecord, TestResultSet
from trend_analyzer import TrendAnalyzer, TrendDirection


def test_trend_analyzer_creation():
    """测试 TrendAnalyzer 创建"""
    analyzer = TrendAnalyzer()
    assert analyzer is not None
    assert hasattr(analyzer, 'std_dev_threshold')
    assert hasattr(analyzer, 'slope_threshold')
    print("✓ TrendAnalyzer 创建成功")


def test_detect_slope():
    """测试斜率计算"""
    analyzer = TrendAnalyzer()

    # 模拟数据：每天增加0.5
    values = [5.5, 6.0, 6.5, 7.0, 7.5]
    times = [
        datetime(2024, 1, 1),
        datetime(2024, 1, 2),
        datetime(2024, 1, 3),
        datetime(2024, 1, 4),
        datetime(2024, 1, 5)
    ]

    slope = analyzer.detect_slope(values, times)
    assert slope > 0, "应该检测到上升趋势"
    print(f"✓ 斜率计算 - 斜率: {slope:.4f}/天")


def test_detect_change_rate():
    """测试变化率计算"""
    analyzer = TrendAnalyzer()

    # 上升
    rate = analyzer.detect_change_rate(5.0, 6.0)
    assert rate == 20.0, f"应为20%，实际为{rate}%"
    print(f"✓ 变化率计算 - 上升: {rate}%")

    # 下降
    rate = analyzer.detect_change_rate(6.0, 4.5)
    assert rate == -25.0, f"应为-25%，实际为{rate}%"
    print(f"✓ 变化率计算 - 下降: {rate}%")


def test_analyze_uptrend():
    """测试上升趋势分析"""
    analyzer = TrendAnalyzer()
    result_set = TestResultSet(patient_id='P001')

    # 血糖逐渐上升
    base_value = 5.5
    for i in range(5):
        value = base_value + i * 0.5
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=value,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=value > 6.1,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    summary = analyzer.analyze(result_set, 'GLU')
    assert summary is not None
    assert summary.direction == TrendDirection.UP
    assert summary.slope > 0
    assert summary.record_count == 5
    print(f"✓ 上升趋势分析 - 方向: {summary.direction.value}, 斜率: {summary.slope:.4f}")


def test_analyze_downtrend():
    """测试下降趋势分析"""
    analyzer = TrendAnalyzer()
    result_set = TestResultSet(patient_id='P001')

    # 血糖逐渐下降
    base_value = 8.0
    for i in range(5):
        value = base_value - i * 0.4
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=value,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=value > 6.1,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    summary = analyzer.analyze(result_set, 'GLU')
    assert summary is not None
    assert summary.direction == TrendDirection.DOWN
    assert summary.slope < 0
    print(f"✓ 下降趋势分析 - 方向: {summary.direction.value}, 斜率: {summary.slope:.4f}")


def test_analyze_stable():
    """测试平稳趋势分析"""
    analyzer = TrendAnalyzer()
    result_set = TestResultSet(patient_id='P001')

    # 血糖保持稳定
    for i in range(5):
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=5.5,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=False,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    summary = analyzer.analyze(result_set, 'GLU')
    assert summary is not None
    assert summary.direction == TrendDirection.STABLE
    print(f"✓ 平稳趋势分析 - 方向: {summary.direction.value}")


def test_analyze_all():
    """测试多项目趋势分析"""
    analyzer = TrendAnalyzer()
    result_set = TestResultSet(patient_id='P001')

    # 添加多个检验项目
    for i in range(5):
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=5.5 + i * 0.2,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=False,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='CHOL',
            test_name='胆固醇',
            result_value=4.5 - i * 0.1,
            unit='mmol/L',
            reference_range='3.1-5.7',
            is_abnormal=False,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    summaries = analyzer.analyze_all(result_set)
    assert len(summaries) == 2
    print(f"✓ 多项目趋势分析 - 分析了 {len(summaries)} 个检验项目")


def test_inflexion_detection():
    """测试拐点检测"""
    analyzer = TrendAnalyzer()
    result_set = TestResultSet(patient_id='P001')

    # 添加有异常值的数据
    values = [5.0, 5.5, 12.0, 5.5, 6.0]  # 12.0 是异常高点
    for i, value in enumerate(values):
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=value,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=value > 6.1,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    summary = analyzer.analyze(result_set, 'GLU')
    # 拐点检测可能找到异常点
    print(f"✓ 拐点检测 - 检测到 {len(summary.inflexion_points)} 个拐点")


def test_to_dict():
    """测试趋势摘要转字典"""
    analyzer = TrendAnalyzer()
    result_set = TestResultSet(patient_id='P001')

    for i in range(3):
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=5.5 + i * 0.3,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=False,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    summary = analyzer.analyze(result_set, 'GLU')
    d = summary.to_dict()
    assert 'test_code' in d
    assert 'direction' in d
    assert 'slope' in d
    assert 'change_rate' in d
    print("✓ 趋势摘要转字典正常")


if __name__ == "__main__":
    print("运行趋势分析引擎测试...")
    test_trend_analyzer_creation()
    test_detect_slope()
    test_detect_change_rate()
    test_analyze_uptrend()
    test_analyze_downtrend()
    test_analyze_stable()
    test_analyze_all()
    test_inflexion_detection()
    test_to_dict()
    print("\n所有测试通过！")