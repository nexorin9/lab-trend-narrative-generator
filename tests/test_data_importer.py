"""测试数据导入模块"""
import sys
import os
import tempfile
sys.path.insert(0, 'src')

from datetime import datetime
from data_importer import CSVImporter, create_sample_csv
from data_models import TestRecord, TestResultSet


def test_csv_importer_creation():
    """测试 CSVImporter 创建"""
    importer = CSVImporter()
    assert importer is not None
    assert hasattr(importer, 'errors')
    assert hasattr(importer, 'warnings')
    print("✓ CSVImporter 创建成功")


def test_field_mapping_detection():
    """测试字段映射检测"""
    importer = CSVImporter()
    sample_csv = create_sample_csv()

    try:
        result = importer.import_file(sample_csv)
        assert isinstance(result, TestResultSet)
        assert result.patient_id == "P001"
        assert result.record_count > 0
        print(f"✓ 字段映射检测成功，导入了 {result.record_count} 条记录")
    finally:
        if os.path.exists(sample_csv):
            os.remove(sample_csv)


def test_import_with_patient_id_filter():
    """测试按患者ID筛选"""
    importer = CSVImporter()
    sample_csv = create_sample_csv()

    try:
        result = importer.import_file(sample_csv, patient_id="P001")
        assert result.patient_id == "P001"
        print("✓ 患者ID筛选正常")
    finally:
        if os.path.exists(sample_csv):
            os.remove(sample_csv)


def test_parse_value():
    """测试数值解析"""
    importer = CSVImporter()

    # 正常数值
    assert importer._parse_value(5.5) == 5.5
    assert importer._parse_value("5.5") == 5.5

    # 带符号的数值
    assert importer._parse_value("<5.5") == 5.5
    assert importer._parse_value(">5.5") == 5.5

    # 空值
    assert importer._parse_value("") == 0.0

    print("✓ 数值解析正常")


def test_parse_abnormal():
    """测试异常标志解析"""
    importer = CSVImporter()

    # 布尔值
    assert importer._parse_abnormal(True) == True
    assert importer._parse_abnormal(False) == False

    # 字符串
    assert importer._parse_abnormal("true") == True
    assert importer._parse_abnormal("false") == False
    assert importer._parse_abnormal("1") == True
    assert importer._parse_abnormal("0") == False
    assert importer._parse_abnormal("异常") == True
    assert importer._parse_abnormal("正常") == False

    print("✓ 异常标志解析正常")


def test_datetime_standardization():
    """测试日期时间标准化"""
    importer = CSVImporter()

    # 正常格式
    dt = importer._standardize_datetime("2024-01-01 08:00:00")
    assert isinstance(dt, datetime)
    assert dt.year == 2024
    assert dt.month == 1
    assert dt.day == 1

    # 另一种格式
    dt2 = importer._standardize_datetime("2024/01/01")
    assert dt2.year == 2024
    assert dt2.month == 1
    assert dt2.day == 1

    # datetime 对象
    dt3 = importer._standardize_datetime(datetime(2024, 1, 1, 8, 0, 0))
    assert dt3 == datetime(2024, 1, 1, 8, 0, 0)

    print("✓ 日期时间标准化正常")


def test_create_sample_csv():
    """测试示例CSV创建"""
    csv_path = create_sample_csv()
    assert os.path.exists(csv_path)

    # 读取并验证
    with open(csv_path, 'r', encoding='utf-8') as f:
        content = f.read()
        assert "PatientID" in content
        assert "GLU" in content

    # 清理
    os.remove(csv_path)
    print("✓ 示例CSV创建正常")


if __name__ == "__main__":
    print("运行数据导入模块测试...")
    test_csv_importer_creation()
    test_parse_value()
    test_parse_abnormal()
    test_datetime_standardization()
    test_create_sample_csv()
    test_field_mapping_detection()
    test_import_with_patient_id_filter()
    print("\n所有测试通过！")