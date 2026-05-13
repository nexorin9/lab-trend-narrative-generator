"""
异常标志标准化模块
将不同系统的异常标志（H/L/↑/↓/↑↑/↓↓/正常/偏高/偏低等）标准化为统一枚举
"""
from enum import Enum
from typing import Optional, Tuple


class AbnormalLevel(str, Enum):
    """异常等级枚举（与 data_models.py 保持一致）"""
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    HIGHHIGH = "HIGHHIGH"
    LOW = "LOW"
    LOWLOW = "LOWLOW"
    UNKNOWN = "UNKNOWN"


class AbnormalNormalizer:
    """异常标志标准化器"""

    # 异常标志映射表（支持多种输入格式）
    FLAG_MAPPINGS = {
        # 字符形式 - 高
        'H': AbnormalLevel.HIGH,
        'HH': AbnormalLevel.HIGHHIGH,
        'HHH': AbnormalLevel.HIGHHIGH,
        # 字符形式 - 低
        'L': AbnormalLevel.LOW,
        'LL': AbnormalLevel.LOWLOW,
        'LLL': AbnormalLevel.LOWLOW,
        # 符号形式 - 高
        '↑': AbnormalLevel.HIGH,
        '↑↑': AbnormalLevel.HIGHHIGH,
        '⬆': AbnormalLevel.HIGH,
        '⬆⬆': AbnormalLevel.HIGHHIGH,
        '↑↑↑': AbnormalLevel.HIGHHIGH,
        # 符号形式 - 低
        '↓': AbnormalLevel.LOW,
        '↓↓': AbnormalLevel.LOWLOW,
        '⬇': AbnormalLevel.LOW,
        '⬇⬇': AbnormalLevel.LOWLOW,
        '↓↓↓': AbnormalLevel.LOWLOW,
        # 中文形式 - 高
        '高': AbnormalLevel.HIGH,
        '偏高': AbnormalLevel.HIGH,
        '过高': AbnormalLevel.HIGH,
        '高于正常': AbnormalLevel.HIGH,
        '显著偏高': AbnormalLevel.HIGHHIGH,
        '严重偏高': AbnormalLevel.HIGHHIGH,
        # 中文形式 - 低
        '低': AbnormalLevel.LOW,
        '偏低': AbnormalLevel.LOW,
        '过低': AbnormalLevel.LOW,
        '低于正常': AbnormalLevel.LOW,
        '显著偏低': AbnormalLevel.LOWLOW,
        '严重偏低': AbnormalLevel.LOWLOW,
        # 英文形式
        'HIGH': AbnormalLevel.HIGH,
        'LOW': AbnormalLevel.LOW,
        'NORMAL': AbnormalLevel.NORMAL,
        'ABNORMAL': AbnormalLevel.HIGH,
        'HIGH HIGH': AbnormalLevel.HIGHHIGH,
        'LOW LOW': AbnormalLevel.LOWLOW,
        'CRITICAL HIGH': AbnormalLevel.HIGHHIGH,
        'CRITICAL LOW': AbnormalLevel.LOWLOW,
        # 数字形式（有时系统用数字表示）
        '1': AbnormalLevel.HIGH,
        '2': AbnormalLevel.HIGHHIGH,
        '-1': AbnormalLevel.LOW,
        '-2': AbnormalLevel.LOWLOW,
    }

    # 正常标志映射
    NORMAL_FLAGS = {
        '正常', 'N', '0', '0.0', 'negative', 'neg', 'nil',
        '未见异常', '无异常', '在正常范围内', '参考范围内',
        '参考值内', '范围内', '正常范围', '-', ' ', ''
    }

    def __init__(self, strict_mode: bool = False):
        """
        初始化标准化器

        Args:
            strict_mode: 严格模式，未知标志时抛出异常；否则返回 UNKNOWN
        """
        self.strict_mode = strict_mode

    def normalize(self, raw_flag: Optional[str]) -> AbnormalLevel:
        """
        将原始异常标志标准化为 AbnormalLevel 枚举

        Args:
            raw_flag: 原始异常标志（如 H/L/↑/↓/偏高/偏低等）

        Returns:
            AbnormalLevel 枚举值
        """
        if raw_flag is None:
            return AbnormalLevel.UNKNOWN

        # 字符串化并清理
        flag_str = str(raw_flag).strip()

        if not flag_str:
            return AbnormalLevel.UNKNOWN

        # 大小写不敏感处理
        flag_upper = flag_str.upper()

        # 先检查是否在正常标志集合中
        if flag_upper in (f.upper() for f in self.NORMAL_FLAGS):
            return AbnormalLevel.NORMAL

        # 精确匹配
        if flag_str in self.FLAG_MAPPINGS:
            return self.FLAG_MAPPINGS[flag_str]

        # 大小写不敏感匹配
        for key, value in self.FLAG_MAPPINGS.items():
            if key.upper() == flag_upper:
                return value

        # 前缀匹配（处理如 "H (偏高)" 这类带说明的标志）
        for key, value in self.FLAG_MAPPINGS.items():
            if flag_str.startswith(key) or flag_upper.startswith(key.upper()):
                return value

        # 未知标志
        if self.strict_mode:
            raise ValueError(f"未知的异常标志: {raw_flag}")
        return AbnormalLevel.UNKNOWN

    def normalize_with_reference(
        self,
        raw_flag: Optional[str],
        reference_range: Optional[str],
        result_value: Optional[float] = None
    ) -> Tuple[AbnormalLevel, str]:
        """
        结合参考范围标准化异常标志

        当原始标志不明确时（如为空或与参考范围不符），
        可根据参考范围和实际值进行复合判断

        Args:
            raw_flag: 原始异常标志
            reference_range: 参考范围字符串（如 "3.5-5.5" 或 "≤6.1"）
            result_value: 实际检测值

        Returns:
            Tuple[AbnormalLevel, str]: (标准化结果, 判断依据)
        """
        # 先标准化原始标志
        flag_level = self.normalize(raw_flag)

        # 如果原始标志已明确，返回
        if flag_level != AbnormalLevel.UNKNOWN:
            return flag_level, f"基于原始标志: {raw_flag}"

        # 如果没有参考范围或数值，无法进一步判断
        if not reference_range or result_value is None:
            return AbnormalLevel.UNKNOWN, "信息不足，无法判断"

        # 解析参考范围
        ref_low, ref_high = self._parse_reference_range(reference_range)

        if ref_low is None and ref_high is None:
            return AbnormalLevel.UNKNOWN, "无法解析参考范围"

        # 根据数值与参考范围比较判断
        if ref_high is not None and result_value > ref_high:
            # 高于参考范围上限
            if result_value > ref_high * 1.5:
                return AbnormalLevel.HIGHHIGH, f"数值{result_value}远超参考范围上限{ref_high}"
            return AbnormalLevel.HIGH, f"数值{result_value}高于参考范围上限{ref_high}"

        if ref_low is not None and result_value < ref_low:
            # 低于参考范围下限
            if result_value < ref_low * 0.5:
                return AbnormalLevel.LOWLOW, f"数值{result_value}远低于参考范围下限{ref_low}"
            return AbnormalLevel.LOW, f"数值{result_value}低于参考范围下限{ref_low}"

        return AbnormalLevel.NORMAL, "数值在参考范围内"

    def _parse_reference_range(self, reference_range: str) -> Tuple[Optional[float], Optional[float]]:
        """
        解析参考范围字符串

        Args:
            reference_range: 参考范围字符串

        Returns:
            Tuple[下限, 上限]，无法解析时为 None
        """
        if not reference_range:
            return None, None

        import re
        ref = reference_range.strip()

        # 处理 "3.5-5.5" 格式
        match = re.match(r'^([\d.]+)\s*[-–—]\s*([\d.]+)$', ref)
        if match:
            try:
                low = float(match.group(1))
                high = float(match.group(2))
                return low, high
            except ValueError:
                pass

        # 处理 "≤6.1" 或 "<=6.1" 格式
        match = re.match(r'^[≤<]=?\s*([\d.]+)$', ref)
        if match:
            try:
                high = float(match.group(1))
                return None, high
            except ValueError:
                pass

        # 处理 "≥3.5" 或 ">=3.5" 格式
        match = re.match(r'^[≥>]=?\s*([\d.]+)$', ref)
        if match:
            try:
                low = float(match.group(1))
                return low, None
            except ValueError:
                pass

        # 处理 ">6.1" 或 "6.1<" 格式（较少见）
        match = re.match(r'^>\s*([\d.]+)$', ref)
        if match:
            try:
                high = float(match.group(1))
                return None, high
            except ValueError:
                pass

        return None, None

    def batch_normalize(self, flags: list) -> list:
        """
        批量标准化异常标志

        Args:
            flags: 原始异常标志列表

        Returns:
            标准化后的 AbnormalLevel 列表
        """
        return [self.normalize(f) for f in flags]

    def get_severity_description(self, level: AbnormalLevel) -> str:
        """
        获取异常等级的描述文本

        Args:
            level: 异常等级

        Returns:
            中文描述
        """
        descriptions = {
            AbnormalLevel.NORMAL: "正常",
            AbnormalLevel.HIGH: "偏高",
            AbnormalLevel.HIGHHIGH: "显著偏高",
            AbnormalLevel.LOW: "偏低",
            AbnormalLevel.LOWLOW: "显著偏低",
            AbnormalLevel.UNKNOWN: "未知",
        }
        return descriptions.get(level, "未知")