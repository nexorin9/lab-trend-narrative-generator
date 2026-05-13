"""
数据验证模块 - 实现检验数据的完整性验证和一致性校验
"""
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass, field

from data_models import TestRecord, TestResultSet


@dataclass
class ValidationResult:
    """验证结果数据类"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    passed_checks: List[str] = field(default_factory=list)

    def add_error(self, message: str) -> None:
        """添加错误"""
        self.errors.append(message)
        self.is_valid = False

    def add_warning(self, message: str) -> None:
        """添加警告（不影响有效性）"""
        self.warnings.append(message)

    def add_passed(self, message: str) -> None:
        """添加通过的检查"""
        self.passed_checks.append(message)


@dataclass
class DuplicateInfo:
    """重复记录信息"""
    record_indices: List[int]
    duplicate_count: int
    reason: str


class DataValidator:
    """数据验证器类"""

    # 常见检验项目的合理值范围 (min, max)
    REASONABLE_RANGES = {
        # 血糖 (mmol/L)
        'GLU': (0.0, 50.0),
        'GLU_B': (0.0, 50.0),
        # 血红蛋白 (g/L)
        'HGB': (0.0, 300.0),
        # 血小板 (10^9/L)
        'PLT': (0.0, 1000.0),
        # 白细胞 (10^9/L)
        'WBC': (0.0, 500.0),
        # 红细胞 (10^12/L)
        'RBC': (0.0, 10.0),
        # 肌酐 (μmol/L)
        'CREA': (0.0, 20000.0),
        # 尿素氮 (mmol/L)
        'BUN': (0.0, 100.0),
        # ALT (U/L)
        'ALT': (0.0, 10000.0),
        # AST (U/L)
        'AST': (0.0, 10000.0),
        # 体温 (℃)
        'TEMP': (35.0, 42.0),
        # 血压收缩压 (mmHg)
        'SBP': (50.0, 300.0),
        # 血压舒张压 (mmHg)
        'DBP': (30.0, 200.0),
    }

    def __init__(self, strict_mode: bool = False):
        """
        初始化验证器

        Args:
            strict_mode: 严格模式，对警告也会导致验证失败
        """
        self.strict_mode = strict_mode

    def validate_required_fields(self, record: TestRecord) -> ValidationResult:
        """
        验证必填字段

        Args:
            record: 检验记录

        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult(is_valid=True)

        # 检查必填字段
        if not record.patient_id or record.patient_id.strip() == '':
            result.add_error("患者ID（patient_id）不能为空")

        if not record.test_code or record.test_code.strip() == '':
            result.add_error("检验项目编码（test_code）不能为空")

        if record.result_value is None:
            result.add_error("检验结果值（result_value）不能为空")

        if record.sample_time is None:
            result.add_error("采样时间（sample_time）不能为空")

        # 记录通过的检查
        if record.patient_id and record.patient_id.strip():
            result.add_passed("患者ID已填写")
        if record.test_code and record.test_code.strip():
            result.add_passed("检验项目编码已填写")
        if record.result_value is not None:
            result.add_passed("检验结果值已填写")
        if record.sample_time is not None:
            result.add_passed("采样时间已填写")

        return result

    def validate_value_range(self, record: TestRecord) -> ValidationResult:
        """
        验证数值在合理范围内

        Args:
            record: 检验记录

        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult(is_valid=True)

        # 如果没有数值，跳过范围检查
        if record.result_value is None:
            result.add_warning("无检验结果值，跳过范围检查")
            return result

        # 检查是否在预设范围内
        test_code_upper = record.test_code.upper() if record.test_code else ''
        if test_code_upper in self.REASONABLE_RANGES:
            min_val, max_val = self.REASONABLE_RANGES[test_code_upper]
            if record.result_value < min_val or record.result_value > max_val:
                result.add_warning(
                    f"检验项目 {record.test_code} 的值 {record.result_value} "
                    f"超出合理范围 [{min_val}, {max_val}]"
                )
            else:
                result.add_passed(f"{record.test_code} 值在合理范围内")

        # 通用检查：结果值不能为负数（某些特殊检验项目除外）
        if record.result_value < 0:
            result.add_error(f"检验结果值不能为负数: {record.result_value}")

        # 检查是否为有限的数值
        import math
        if not math.isfinite(record.result_value):
            result.add_error(f"检验结果值不是有限数值: {record.result_value}")

        return result

    def validate_temporal_consistency(self, record: TestRecord) -> ValidationResult:
        """
        验证时间一致性（采样时间不晚于报告时间）

        Args:
            record: 检验记录

        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult(is_valid=True)

        # 如果缺少时间字段，跳过检查
        if record.sample_time is None:
            result.add_warning("缺少采样时间，跳过时间一致性检查")
            return result

        if record.report_time is None:
            result.add_warning("缺少报告时间，跳过时间一致性检查")
            return result

        # 检查采样时间不晚于报告时间
        if record.sample_time > record.report_time:
            result.add_error(
                f"时间矛盾：采样时间（{record.sample_time}）晚于报告时间（{record.report_time}）"
            )
        else:
            result.add_passed("采样时间 <= 报告时间，时间逻辑正常")

        # 计算时间差，警告如果报告时间晚于采样时间太多
        time_diff = record.report_time - record.sample_time
        if time_diff.total_seconds() < 0:
            result.add_error(f"报告时间早于采样时间: 差值 {-time_diff.total_seconds():.0f} 秒")
        elif time_diff.total_seconds() > 7 * 24 * 3600:  # 超过7天
            result.add_warning(
                f"报告时间与采样时间相差 {(time_diff.total_seconds() / 86400):.1f} 天，可能存在延迟"
            )
        else:
            result.add_passed(f"报告时间与采样时间间隔正常 ({(time_diff.total_seconds() / 3600):.1f} 小时)")

        return result

    def validate_duplicates(self, records: List[TestRecord]) -> Tuple[ValidationResult, List[DuplicateInfo]]:
        """
        检测重复记录

        Args:
            records: 检验记录列表

        Returns:
            (ValidationResult, List[DuplicateInfo]): 验证结果和重复信息列表
        """
        result = ValidationResult(is_valid=True)
        duplicate_infos: List[DuplicateInfo] = []

        # 创建去重标识
        seen: Dict[str, List[int]] = {}

        for i, record in enumerate(records):
            # 创建唯一标识：患者ID + 检验项目 + 采样时间 + 结果值
            key_parts = [
                str(record.patient_id) if record.patient_id else '',
                str(record.test_code) if record.test_code else '',
                record.sample_time.isoformat() if record.sample_time else '',
                str(record.result_value) if record.result_value is not None else ''
            ]
            key = '|'.join(key_parts)

            if key not in seen:
                seen[key] = []
            seen[key].append(i)

        # 检查重复
        for key, indices in seen.items():
            if len(indices) > 1:
                duplicate_infos.append(DuplicateInfo(
                    record_indices=indices,
                    duplicate_count=len(indices),
                    reason=f"患者ID、检验项目、采样时间和结果值完全相同"
                ))
                result.add_warning(
                    f"检测到 {len(indices)} 条重复记录（索引: {indices}）"
                )

        if not duplicate_infos:
            result.add_passed("未检测到重复记录")

        return result, duplicate_infos

    def validate_record(self, record: TestRecord) -> ValidationResult:
        """
        执行完整的单条记录验证

        Args:
            record: 检验记录

        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult(is_valid=True)

        # 1. 必填字段验证
        required_result = self.validate_required_fields(record)
        result.errors.extend(required_result.errors)
        result.warnings.extend(required_result.warnings)
        result.passed_checks.extend(required_result.passed_checks)

        # 2. 数值范围验证
        if result.is_valid or len(result.errors) == 0:
            value_result = self.validate_value_range(record)
            result.errors.extend(value_result.errors)
            result.warnings.extend(value_result.warnings)
            result.passed_checks.extend(value_result.passed_checks)

        # 3. 时间一致性验证
        temporal_result = self.validate_temporal_consistency(record)
        result.errors.extend(temporal_result.errors)
        result.warnings.extend(temporal_result.warnings)
        result.passed_checks.extend(temporal_result.passed_checks)

        # 更新有效性状态
        if result.errors:
            result.is_valid = False

        return result

    def validate_result_set(self, result_set: TestResultSet) -> Dict[str, Any]:
        """
        验证完整的检验结果集

        Args:
            result_set: 检验结果集

        Returns:
            Dict: 包含各验证维度的结果
        """
        records = result_set.records
        total = len(records)

        # 统计
        valid_count = 0
        error_records: List[Dict[str, Any]] = []
        warning_records: List[Dict[str, Any]] = []

        # 逐条验证
        for i, record in enumerate(records):
            validation = self.validate_record(record)
            if validation.is_valid:
                valid_count += 1
            if validation.errors:
                error_records.append({
                    'record_index': i,
                    'patient_id': record.patient_id,
                    'test_code': record.test_code,
                    'errors': validation.errors
                })
            if validation.warnings:
                warning_records.append({
                    'record_index': i,
                    'patient_id': record.patient_id,
                    'test_code': record.test_code,
                    'warnings': validation.warnings
                })

        # 重复检测
        duplicate_result, duplicate_infos = self.validate_duplicates(records)

        # 返回汇总
        return {
            'total_records': total,
            'valid_records': valid_count,
            'invalid_records': total - valid_count,
            'validation_rate': valid_count / total if total > 0 else 0,
            'error_records': error_records,
            'warning_records': warning_records,
            'duplicate_infos': [
                {
                    'indices': di.record_indices,
                    'count': di.duplicate_count,
                    'reason': di.reason
                }
                for di in duplicate_infos
            ],
            'has_critical_errors': len(error_records) > 0,
            'has_warnings': len(warning_records) > 0 or len(duplicate_infos) > 0
        }

    @staticmethod
    def format_validation_report(validation_result: Dict[str, Any]) -> str:
        """
        格式化验证报告为可读字符串

        Args:
            validation_result: validate_result_set 返回的结果

        Returns:
            str: 格式化的报告字符串
        """
        lines = []
        lines.append("=" * 60)
        lines.append("数据验证报告")
        lines.append("=" * 60)
        lines.append(f"总记录数: {validation_result['total_records']}")
        lines.append(f"有效记录: {validation_result['valid_records']}")
        lines.append(f"无效记录: {validation_result['invalid_records']}")
        lines.append(f"验证通过率: {validation_result['validation_rate']:.1%}")
        lines.append("")

        if validation_result['error_records']:
            lines.append(f"错误记录 ({len(validation_result['error_records'])} 条):")
            for err in validation_result['error_records']:
                lines.append(f"  - 索引 {err['record_index']}: 患者 {err['patient_id']}, 项目 {err['test_code']}")
                for e in err['errors']:
                    lines.append(f"    错误: {e}")
            lines.append("")

        if validation_result['warning_records']:
            lines.append(f"警告记录 ({len(validation_result['warning_records'])} 条):")
            for warn in validation_result['warning_records']:
                lines.append(f"  - 索引 {warn['record_index']}: 患者 {warn['patient_id']}, 项目 {warn['test_code']}")
                for w in warn['warnings']:
                    lines.append(f"    警告: {w}")
            lines.append("")

        if validation_result['duplicate_infos']:
            lines.append(f"重复记录 ({len(validation_result['duplicate_infos'])} 组):")
            for dup in validation_result['duplicate_infos']:
                lines.append(f"  - 索引 {dup['indices']}: {dup['count']} 条重复, 原因: {dup['reason']}")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)