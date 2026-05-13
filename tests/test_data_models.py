"""测试数据模型模块"""
import sys
sys.path.insert(0, 'src')

from datetime import datetime
from data_models import TestRecord, TestResultSet, AbnormalLevel


def test_test_record_creation():
    """测试 TestRecord 创建"""
    record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        unit="mmol/L",
        reference_range="3.9-6.1",
        is_abnormal=False,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    )
    assert record.patient_id == "P001"
    assert record.test_code == "GLU"
    assert record.result_value == 5.5
    print("✓ TestRecord 创建成功")


def test_test_record_parsing():
    """测试字段解析"""
    # 测试字符串数字解析
    record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value="5.5",  # 字符串
        sample_time="2024-01-01 08:00:00",  # 字符串时间
        report_time="2024-01-01 10:00:00"
    )
    assert record.result_value == 5.5
    assert isinstance(record.sample_time, datetime)
    print("✓ 字段解析正常")


def test_result_set_operations():
    """测试 TestResultSet 操作"""
    result_set = TestResultSet(patient_id="P001")

    # 添加记录
    result_set.add_record(TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=1
    ))
    result_set.add_record(TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=6.5,
        sample_time=datetime(2024, 1, 2, 8, 0),
        report_time=datetime(2024, 1, 2, 10, 0),
        order_index=2
    ))
    result_set.add_record(TestRecord(
        patient_id="P001",
        test_code="HGB",
        test_name="血红蛋白",
        result_value=140.0,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0),
        order_index=3
    ))

    assert result_set.record_count == 3
    assert len(result_set.test_codes) == 2
    assert "GLU" in result_set.test_codes
    assert "HGB" in result_set.test_codes

    # 按编码筛选
    glu_records = result_set.get_records_by_code("GLU")
    assert len(glu_records) == 2

    # 排序
    sorted_records = result_set.get_sorted_records()
    assert len(sorted_records) == 3
    assert sorted_records[0].sample_time <= sorted_records[1].sample_time

    print("✓ TestResultSet 操作正常")


def test_to_dict():
    """测试字典转换"""
    record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    d = record.to_dict()
    assert d['patient_id'] == "P001"
    assert d['test_code'] == "GLU"
    assert 'sample_time' in d
    print("✓ 字典转换正常")


def test_from_dict():
    """测试从字典创建"""
    data = {
        'patient_id': "P001",
        'test_code': "GLU",
        'test_name': "血糖",
        'result_value': 5.5,
        'sample_time': "2024-01-01T08:00:00",
        'report_time': "2024-01-01T10:00:00",
        'order_index': 1
    }
    record = TestRecord.from_dict(data)
    assert record.patient_id == "P001"
    assert record.result_value == 5.5
    print("✓ 从字典创建正常")


if __name__ == "__main__":
    print("运行数据模型测试...")
    test_test_record_creation()
    test_test_record_parsing()
    test_result_set_operations()
    test_to_dict()
    test_from_dict()
    print("\n所有测试通过！")