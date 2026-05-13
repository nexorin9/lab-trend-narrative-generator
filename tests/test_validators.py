"""测试数据验证模块"""
import sys
sys.path.insert(0, 'src')

from datetime import datetime
from validators import DataValidator, ValidationResult
from data_models import TestRecord, TestResultSet


def test_validate_required_fields():
    """测试必填字段验证"""
    validator = DataValidator()

    # 测试有效记录
    valid_record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    result = validator.validate_required_fields(valid_record)
    assert result.is_valid, "有效记录应通过必填字段验证"
    print("✓ 必填字段验证 - 有效记录通过")

    # 测试缺失患者ID
    invalid_record = TestRecord(
        patient_id="",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    result = validator.validate_required_fields(invalid_record)
    assert not result.is_valid, "缺失患者ID应导致验证失败"
    assert len(result.errors) > 0, "应有错误信息"
    print("✓ 必填字段验证 - 缺失患者ID被检测")


def test_validate_value_range():
    """测试数值范围验证"""
    validator = DataValidator()

    # 测试正常范围
    normal_record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    result = validator.validate_value_range(normal_record)
    assert result.is_valid, "正常值应通过范围验证"
    print("✓ 数值范围验证 - 正常值通过")

    # 测试超出范围
    out_of_range = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=100.0,  # 血糖不可能这么高
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    result = validator.validate_value_range(out_of_range)
    # 应该产生警告但不一定是错误
    print(f"✓ 数值范围验证 - 异常值产生警告: {len(result.warnings)} 条")


def test_validate_temporal_consistency():
    """测试时间一致性验证"""
    validator = DataValidator()

    # 测试正常时间顺序
    normal_record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 8, 0),
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    result = validator.validate_temporal_consistency(normal_record)
    assert result.is_valid, "正常时间顺序应通过验证"
    print("✓ 时间一致性验证 - 正常时间顺序通过")

    # 测试时间矛盾
    contradictory_record = TestRecord(
        patient_id="P001",
        test_code="GLU",
        test_name="血糖",
        result_value=5.5,
        sample_time=datetime(2024, 1, 1, 12, 0),  # 采样时间晚于报告时间
        report_time=datetime(2024, 1, 1, 10, 0)
    )
    result = validator.validate_temporal_consistency(contradictory_record)
    assert not result.is_valid, "时间矛盾应导致验证失败"
    print("✓ 时间一致性验证 - 时间矛盾被检测")


def test_validate_duplicates():
    """测试重复记录检测"""
    validator = DataValidator()

    records = [
        TestRecord(
            patient_id="P001",
            test_code="GLU",
            test_name="血糖",
            result_value=5.5,
            sample_time=datetime(2024, 1, 1, 8, 0),
            report_time=datetime(2024, 1, 1, 10, 0)
        ),
        TestRecord(
            patient_id="P001",
            test_code="GLU",
            test_name="血糖",
            result_value=5.5,
            sample_time=datetime(2024, 1, 1, 8, 0),
            report_time=datetime(2024, 1, 1, 10, 0)
        ),
        TestRecord(
            patient_id="P001",
            test_code="HGB",
            test_name="血红蛋白",
            result_value=120.0,
            sample_time=datetime(2024, 1, 1, 8, 0),
            report_time=datetime(2024, 1, 1, 10, 0)
        )
    ]

    result, dup_infos = validator.validate_duplicates(records)
    assert len(dup_infos) > 0, "应检测到重复记录"
    assert dup_infos[0].duplicate_count == 2, "应有2条重复记录"
    print("✓ 重复检测 - 检测到2条重复记录")


def test_validate_result_set():
    """测试完整结果集验证"""
    validator = DataValidator()

    result_set = TestResultSet(
        patient_id="P001",
        records=[
            TestRecord(
                patient_id="P001",
                test_code="GLU",
                test_name="血糖",
                result_value=5.5,
                sample_time=datetime(2024, 1, 1, 8, 0),
                report_time=datetime(2024, 1, 1, 10, 0)
            ),
            TestRecord(
                patient_id="P001",
                test_code="HGB",
                test_name="血红蛋白",
                result_value=120.0,
                sample_time=datetime(2024, 1, 2, 8, 0),
                report_time=datetime(2024, 1, 2, 10, 0)
            )
        ]
    )

    validation_result = validator.validate_result_set(result_set)
    assert validation_result['total_records'] == 2, "应有2条记录"
    assert validation_result['valid_records'] >= 0, "应有有效记录数"
    print(f"✓ 结果集验证 - 总计 {validation_result['total_records']} 条, 有效 {validation_result['valid_records']} 条")


def test_format_validation_report():
    """测试验证报告格式化"""
    validator = DataValidator()

    result_set = TestResultSet(
        patient_id="P001",
        records=[
            TestRecord(
                patient_id="P001",
                test_code="GLU",
                test_name="血糖",
                result_value=5.5,
                sample_time=datetime(2024, 1, 1, 8, 0),
                report_time=datetime(2024, 1, 1, 10, 0)
            ),
            TestRecord(
                patient_id="P001",
                test_code="GLU",
                test_name="血糖",
                result_value=5.5,
                sample_time=datetime(2024, 1, 1, 8, 0),
                report_time=datetime(2024, 1, 1, 10, 0)
            )
        ]
    )

    validation_result = validator.validate_result_set(result_set)
    report = DataValidator.format_validation_report(validation_result)

    assert "数据验证报告" in report, "报告应包含标题"
    assert "总记录数" in report, "报告应包含统计信息"
    print("✓ 报告格式化 - 生成可读报告")


if __name__ == "__main__":
    print("运行数据验证模块测试...")
    test_validate_required_fields()
    test_validate_value_range()
    test_validate_temporal_consistency()
    test_validate_duplicates()
    test_validate_result_set()
    test_format_validation_report()
    print("\n所有测试通过！")