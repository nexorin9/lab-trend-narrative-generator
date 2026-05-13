"""
数据脱敏模块 - 对导出的报告和日志进行数据脱敏处理，保护患者隐私
"""
import re
from typing import List, Dict, Any, Optional
from datetime import datetime


class DataMasker:
    """数据脱敏器"""

    def __init__(self, mask_name_enabled: bool = True, mask_dob_enabled: bool = True):
        """
        初始化脱敏器

        Args:
            mask_name_enabled: 是否启用姓名脱敏
            mask_dob_enabled: 是否启用出生日期脱敏
        """
        self.mask_name_enabled = mask_name_enabled
        self.mask_dob_enabled = mask_dob_enabled

    def mask_patient_id(self, patient_id: str) -> str:
        """
        患者ID脱敏

        规则：保留第一位字符 + **** + 末4位
        示例：P123456789 → P****6789

        Args:
            patient_id: 原始患者ID

        Returns:
            脱敏后的患者ID
        """
        if patient_id is None:
            return "****"

        patient_id = str(patient_id).strip()
        if len(patient_id) <= 6:
            return patient_id

        # 保留第一位字符
        prefix = patient_id[0]
        # 保留末4位
        suffix = patient_id[-4:]
        # 中间用 **** 替换
        return f"{prefix}****{suffix}"

    def mask_name(self, name: str) -> str:
        """
        姓名脱敏

        规则：仅保留姓氏（第一个字符），其余替换为单个 *
        示例：张三 → 张*
        示例：欧阳娜娜 → 欧*

        Args:
            name: 原始姓名

        Returns:
            脱敏后的姓名
        """
        if not self.mask_name_enabled or not name:
            return name

        if len(name) == 1:
            return name
        # 保留第一个字符（姓氏），用一个 * 替代其余
        return name[0] + '*'

    def mask_date_of_birth(self, dob: Any) -> str:
        """
        出生日期脱敏

        规则：仅保留年月，隐藏具体日期
        支持日期时间对象和字符串格式

        Args:
            dob: 原始出生日期

        Returns:
            脱敏后的日期字符串（YYYY-MM格式）
        """
        if not self.mask_dob_enabled:
            return str(dob)

        if isinstance(dob, datetime):
            return dob.strftime('%Y-%m')
        elif isinstance(dob, str):
            # 尝试解析并格式化
            formats = [
                '%Y-%m-%d',
                '%Y/%m/%d',
                '%Y%m%d',
                '%Y-%m-%d %H:%M:%S',
            ]
            for fmt in formats:
                try:
                    dt = datetime.strptime(dob.strip(), fmt)
                    return dt.strftime('%Y-%m')
                except ValueError:
                    continue
        return str(dob)

    def mask_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        对单条检验记录进行脱敏

        Args:
            record: 原始记录字典

        Returns:
            脱敏后的记录
        """
        masked = record.copy()
        # 脱敏患者ID
        if 'patient_id' in masked:
            masked['patient_id'] = self.mask_patient_id(str(masked['patient_id']))
        # 脱敏姓名（如有）
        if 'patient_name' in masked:
            masked['patient_name'] = self.mask_name(str(masked['patient_name']))
        # 脱敏出生日期（如有）
        if 'date_of_birth' in masked:
            masked['date_of_birth'] = self.mask_date_of_birth(masked['date_of_birth'])
        return masked

    def mask_records(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        对多条检验记录进行批量脱敏

        Args:
            records: 原始记录列表

        Returns:
            脱敏后的记录列表
        """
        return [self.mask_record(r) for r in records]

    def mask_result_set(self, result_set: Dict[str, Any]) -> Dict[str, Any]:
        """
        对检验结果集进行脱敏

        Args:
            result_set: 原始结果集（含 patient_id 和 records）

        Returns:
            脱敏后的结果集
        """
        masked = result_set.copy()
        # 脱敏患者ID
        if 'patient_id' in masked:
            masked['patient_id'] = self.mask_patient_id(str(masked['patient_id']))
        # 脱敏记录列表
        if 'records' in masked:
            masked['records'] = self.mask_records(masked['records'])
        return masked

    def mask_report_html(self, html_content: str) -> str:
        """
        对HTML报告内容进行脱敏（基础版）

        Args:
            html_content: 原始HTML内容

        Returns:
            脱敏后的HTML内容
        """
        # 脱敏患者ID（匹配各种模式）
        html_content = re.sub(
            r'(patient[_-]?id["\s:=]+["\s]*)([A-Za-z0-9]{6,})',
            lambda m: m.group(1) + self.mask_patient_id(m.group(2)),
            html_content,
            flags=re.IGNORECASE
        )
        # 脱敏姓名
        html_content = re.sub(
            r'(patient[_-]?name["\s:=]+["\s]*)([^\s"<]{2,})',
            lambda m: m.group(1) + self.mask_name(m.group(2)),
            html_content,
            flags=re.IGNORECASE
        )
        return html_content

    def get_config(self) -> Dict[str, bool]:
        """获取当前脱敏配置"""
        return {
            'mask_name_enabled': self.mask_name_enabled,
            'mask_dob_enabled': self.mask_dob_enabled,
        }

    def set_config(self, mask_name_enabled: Optional[bool] = None, mask_dob_enabled: Optional[bool] = None) -> None:
        """设置脱敏配置"""
        if mask_name_enabled is not None:
            self.mask_name_enabled = mask_name_enabled
        if mask_dob_enabled is not None:
            self.mask_dob_enabled = mask_dob_enabled