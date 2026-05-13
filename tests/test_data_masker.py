"""
测试数据脱敏模块
"""
import pytest
from datetime import datetime
from src.data_masker import DataMasker


class TestDataMasker:
    """数据脱敏器测试"""

    def setup_method(self):
        """每个测试方法前创建新的脱敏器实例"""
        self.masker = DataMasker()

    def test_mask_patient_id_standard(self):
        """测试标准患者ID脱敏"""
        assert self.masker.mask_patient_id("P123456789") == "P****6789"
        assert self.masker.mask_patient_id("A987654321") == "A****4321"
        assert self.masker.mask_patient_id("P001") == "P001"  # 太短不脱敏

    def test_mask_patient_id_edge_cases(self):
        """测试患者ID脱敏边界情况"""
        assert self.masker.mask_patient_id("") == ""
        assert self.masker.mask_patient_id(None) == "****"  # None 返回全掩码
        assert self.masker.mask_patient_id("P123") == "P123"  # 长度<=6不脱敏

    def test_mask_name(self):
        """测试姓名脱敏"""
        assert self.masker.mask_name("张三") == "张*"
        assert self.masker.mask_name("李四") == "李*"
        assert self.masker.mask_name("欧阳娜娜") == "欧*"
        assert self.masker.mask_name("张") == "张"  # 单字不脱敏

    def test_mask_name_disabled(self):
        """测试姓名脱敏禁用"""
        masker_no_name = DataMasker(mask_name_enabled=False)
        assert masker_no_name.mask_name("张三") == "张三"

    def test_mask_date_of_birth(self):
        """测试出生日期脱敏"""
        assert self.masker.mask_date_of_birth(datetime(1990, 5, 15)) == "1990-05"
        assert self.masker.mask_date_of_birth("1990-05-15") == "1990-05"
        assert self.masker.mask_date_of_birth("1990/05/15") == "1990-05"
        assert self.masker.mask_date_of_birth("19900515") == "1990-05"

    def test_mask_date_of_birth_disabled(self):
        """测试出生日期脱敏禁用"""
        masker_no_dob = DataMasker(mask_dob_enabled=False)
        assert masker_no_dob.mask_date_of_birth("1990-05-15") == "1990-05-15"

    def test_mask_record(self):
        """测试单条记录脱敏"""
        record = {
            'patient_id': 'P123456789',
            'patient_name': '张三',
            'date_of_birth': '1990-05-15',
            'test_code': 'GLU',
            'result_value': 5.5,
        }
        masked = self.masker.mask_record(record)
        assert masked['patient_id'] == 'P****6789'
        assert masked['patient_name'] == '张*'
        assert masked['date_of_birth'] == '1990-05'
        assert masked['test_code'] == 'GLU'  # 不应被修改
        assert masked['result_value'] == 5.5  # 不应被修改

    def test_mask_records_batch(self):
        """测试批量记录脱敏"""
        records = [
            {'patient_id': 'P123456789', 'test_code': 'GLU'},
            {'patient_id': 'P987654321', 'test_code': 'HGB'},
        ]
        masked = self.masker.mask_records(records)
        assert masked[0]['patient_id'] == 'P****6789'
        assert masked[1]['patient_id'] == 'P****4321'

    def test_mask_result_set(self):
        """测试结果集脱敏"""
        result_set = {
            'patient_id': 'P123456789',
            'records': [
                {'test_code': 'GLU', 'result_value': 5.5},
                {'test_code': 'HGB', 'result_value': 140},
            ]
        }
        masked = self.masker.mask_result_set(result_set)
        assert masked['patient_id'] == 'P****6789'
        assert masked['records'][0]['test_code'] == 'GLU'

    def test_mask_report_html(self):
        """测试HTML内容脱敏"""
        html = '<div>patient_id: P123456789</div><div>patient_name: 张三</div>'
        masked = self.masker.mask_report_html(html)
        assert 'P****6789' in masked
        assert '张*' in masked
        assert 'P123456789' not in masked

    def test_config(self):
        """测试配置获取和设置"""
        config = self.masker.get_config()
        assert config['mask_name_enabled'] is True
        assert config['mask_dob_enabled'] is True

        self.masker.set_config(mask_name_enabled=False)
        config = self.masker.get_config()
        assert config['mask_name_enabled'] is False