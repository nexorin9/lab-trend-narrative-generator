"""
主数据映射管理模块 - 检验项目编码映射
处理 LOINC/WHO 标准编码与院内编码的映射转换
"""
import json
import os
from typing import Optional, Dict, List
from pathlib import Path


class MasterDataMapper:
    """检验项目主数据映射器"""

    def __init__(self, mapping_file: Optional[str] = None):
        """
        初始化映射器

        Args:
            mapping_file: 映射文件路径，默认使用 data/master_test_codes.json
        """
        if mapping_file is None:
            base_dir = Path(__file__).parent.parent
            mapping_file = base_dir / "data" / "master_test_codes.json"

        self.mapping_file = Path(mapping_file)
        self._local_to_standard: Dict[str, dict] = {}
        self._standard_to_local: Dict[str, dict] = {}
        self._load_mapping()

    def _load_mapping(self) -> None:
        """从 JSON 文件加载映射数据"""
        if not self.mapping_file.exists():
            # 使用内置默认映射
            self._load_default_mapping()
            return

        try:
            with open(self.mapping_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self._local_to_standard = data.get('local_to_standard', {})
            self._standard_to_local = data.get('standard_to_local', {})

        except (json.JSONDecodeError, IOError) as e:
            print(f"警告：无法加载映射文件 {self.mapping_file}: {e}，使用默认映射")
            self._load_default_mapping()

    def _load_default_mapping(self) -> None:
        """加载默认映射数据"""
        # 常用检验项目标准映射（LOINC编码）
        default_codes = {
            # 血糖相关
            'GLU': {'standard_code': '2345-7', 'standard_name': 'Glucose', 'category': '生化'},
            'GLU_B': {'standard_code': '2345-7', 'standard_name': 'Glucose [Mass/volume] in Blood', 'category': '生化'},

            # 肝功能
            'ALT': {'standard_code': '1742-6', 'standard_name': 'Alanine aminotransferase', 'category': '生化'},
            'AST': {'standard_code': '1920-8', 'standard_name': 'Aspartate aminotransferase', 'category': '生化'},
            'ALP': {'standard_code': '6768-6', 'standard_name': 'Alkaline phosphatase', 'category': '生化'},
            'GGT': {'standard_code': '2307-6', 'standard_name': 'Gamma-glutamyltransferase', 'category': '生化'},
            'TBIL': {'standard_code': '1975-2', 'standard_name': 'Bilirubin.total', 'category': '生化'},
            'DBIL': {'standard_code': '1976-0', 'standard_name': 'Bilirubin.direct', 'category': '生化'},

            # 肾功能
            'CREA': {'standard_code': '2160-0', 'standard_name': 'Creatinine', 'category': '生化'},
            'BUN': {'standard_code': '3094-0', 'standard_name': 'Urea nitrogen', 'category': '生化'},
            'UA': {'standard_code': '2484-4', 'standard_name': 'Uric acid', 'category': '生化'},

            # 血脂
            'TC': {'standard_code': '2093-3', 'standard_name': 'Cholesterol.total', 'category': '生化'},
            'TG': {'standard_code': '2571-8', 'standard_name': 'Triglyceride', 'category': '生化'},
            'HDL': {'standard_code': '2085-9', 'standard_name': 'Cholesterol in HDL', 'category': '生化'},
            'LDL': {'standard_code': '2089-1', 'standard_name': 'Cholesterol in LDL', 'category': '生化'},

            # 电解质
            'K': {'standard_code': '2823-3', 'standard_name': 'Potassium', 'category': '电解质'},
            'NA': {'standard_code': '2951-2', 'standard_name': 'Sodium', 'category': '电解质'},
            'CL': {'standard_code': '2075-0', 'standard_name': 'Chloride', 'category': '电解质'},
            'CA': {'standard_code': '17861-6', 'standard_name': 'Calcium', 'category': '电解质'},
            'MG': {'standard_code': '19123-9', 'standard_name': 'Magnesium', 'category': '电解质'},

            # 血常规
            'WBC': {'standard_code': '6690-2', 'standard_name': 'Leukocytes', 'category': '血液'},
            'RBC': {'standard_code': '789-8', 'standard_name': 'Erythrocytes', 'category': '血液'},
            'HGB': {'standard_code': '718-7', 'standard_name': 'Hemoglobin', 'category': '血液'},
            'HCT': {'standard_code': '4544-3', 'standard_name': 'Hematocrit', 'category': '血液'},
            'PLT': {'standard_code': '777-3', 'standard_name': 'Platelets', 'category': '血液'},
            'NEUT': {'standard_code': '753-8', 'standard_name': 'Neutrophils', 'category': '血液'},
            'LYMPH': {'standard_code': '731-8', 'standard_name': 'Lymphocytes', 'category': '血液'},

            # 凝血功能
            'PT': {'standard_code': '3473-6', 'standard_name': 'Prothrombin time', 'category': '凝血'},
            'APTT': {'standard_code': '3173-2', 'standard_name': 'Activated partial thromboplastin time', 'category': '凝血'},
            'FIB': {'standard_code': '49134-7', 'standard_name': 'Fibrinogen', 'category': '凝血'},
            'DD': {'standard_code': '430936009', 'standard_name': 'D-dimer', 'category': '凝血'},

            # 炎症指标
            'CRP': {'standard_code': '1988-5', 'standard_name': 'C-reactive protein', 'category': '炎症'},
            'PCT': {'standard_code': '75244-6', 'standard_name': 'Procalcitonin', 'category': '炎症'},
            'ESR': {'standard_code': '4537-7', 'standard_name': 'Erythrocyte sedimentation rate', 'category': '炎症'},

            # 心肌标志物
            'CK_MB': {'standard_code': '76486-3', 'standard_name': 'Creatine kinase MB', 'category': '心肌'},
            'TNT': {'standard_code': '6598-7', 'standard_name': 'Troponin T', 'category': '心肌'},
            'MYO': {'standard_code': '30166-0', 'standard_name': 'Myoglobin', 'category': '心肌'},
            'NT_proBNP': {'standard_code': '33762-6', 'standard_name': 'NT-proBNP', 'category': '心肌'},

            # 糖化血红蛋白
            'HbA1c': {'standard_code': '4548-4', 'standard_name': 'Hemoglobin A1c', 'category': '代谢'},
        }

        self._local_to_standard = default_codes

        # 构建反向映射
        self._standard_to_local = {}
        for local_code, info in default_codes.items():
            std_code = info['standard_code']
            self._standard_to_local[std_code] = {
                'local_code': local_code,
                'local_name': info['standard_name'],  # 默认使用标准名作为院内名
                'category': info['category']
            }

    def map_to_standard_code(self, local_code: str) -> Optional[dict]:
        """
        将院内编码映射到标准编码（LOINC/WHO）

        Args:
            local_code: 院内编码（如 'GLU', 'ALT'）

        Returns:
            包含 standard_code, standard_name, category 的字典，若未映射返回 None
        """
        if local_code in self._local_to_standard:
            return self._local_to_standard[local_code]

        # 尝试大小写不敏感匹配
        local_upper = local_code.upper()
        if local_upper in self._local_to_standard:
            return self._local_to_standard[local_upper]

        return None

    def map_to_local_code(self, standard_code: str) -> Optional[dict]:
        """
        将标准编码映射到院内编码

        Args:
            standard_code: LOINC/WHO 标准编码

        Returns:
            包含 local_code, local_name, category 的字典，若未映射返回 None
        """
        return self._standard_to_local.get(standard_code)

    def get_category(self, code: str) -> str:
        """
        获取编码所属类别

        Args:
            code: 院内或标准编码

        Returns:
            类别名称（如 '生化', '血液', '电解质'），未找到返回 '未知'
        """
        info = self.map_to_standard_code(code)
        if info is None:
            info = self.map_to_local_code(code)
        return info.get('category', '未知') if info else '未知'

    def get_all_categories(self) -> List[str]:
        """获取所有类别列表"""
        categories = set()
        for info in self._local_to_standard.values():
            if 'category' in info:
                categories.add(info['category'])
        return sorted(list(categories))

    def get_codes_by_category(self, category: str) -> List[dict]:
        """
        获取指定类别的所有编码

        Args:
            category: 类别名称

        Returns:
            该类别下的所有编码信息列表
        """
        result = []
        for local_code, info in self._local_to_standard.items():
            if info.get('category') == category:
                result.append({
                    'local_code': local_code,
                    'standard_code': info.get('standard_code'),
                    'standard_name': info.get('standard_name'),
                })
        return result

    def is_mapped(self, local_code: str) -> bool:
        """
        检查编码是否有标准映射

        Args:
            local_code: 院内编码

        Returns:
            是否已映射
        """
        return local_code in self._local_to_standard or local_code.upper() in self._local_to_standard

    def add_mapping(self, local_code: str, standard_code: str, standard_name: str, category: str = '其他') -> None:
        """
        添加新的映射关系（运行时添加，不持久化）

        Args:
            local_code: 院内编码
            standard_code: 标准编码
            standard_name: 标准名称
            category: 类别
        """
        self._local_to_standard[local_code] = {
            'standard_code': standard_code,
            'standard_name': standard_name,
            'category': category,
        }
        self._standard_to_local[standard_code] = {
            'local_code': local_code,
            'local_name': standard_name,
            'category': category,
        }

    def export_mapping(self, file_path: Optional[str] = None) -> None:
        """
        导出映射到 JSON 文件

        Args:
            file_path: 导出路径，默认覆盖原文件
        """
        if file_path is None:
            file_path = self.mapping_file

        data = {
            'local_to_standard': self._local_to_standard,
            'standard_to_local': self._standard_to_local,
        }

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def create_default_mapping_file() -> None:
    """创建默认的主数据映射文件"""
    mapper = MasterDataMapper()
    # 创建示例文件到 data/master_test_codes.json
    base_dir = Path(__file__).parent.parent
    output_file = base_dir / "data" / "master_test_codes.json"

    # 确保 data 目录存在
    output_file.parent.mkdir(exist_ok=True)

    data = {
        'description': '检验项目主数据映射表（院内编码 ↔ LOINC标准编码）',
        'version': '1.0',
        'local_to_standard': {
            # 血糖
            'GLU': {'standard_code': '2345-7', 'standard_name': 'Glucose', 'category': '生化', 'chinese_name': '葡萄糖'},
            'GLU_B': {'standard_code': '2345-7', 'standard_name': 'Glucose [Mass/volume] in Blood', 'category': '生化', 'chinese_name': '血糖'},

            # 肝功能
            'ALT': {'standard_code': '1742-6', 'standard_name': 'Alanine aminotransferase', 'category': '生化', 'chinese_name': '丙氨酸氨基转移酶'},
            'AST': {'standard_code': '1920-8', 'standard_name': 'Aspartate aminotransferase', 'category': '生化', 'chinese_name': '天门冬氨酸氨基转移酶'},
            'ALP': {'standard_code': '6768-6', 'standard_name': 'Alkaline phosphatase', 'category': '生化', 'chinese_name': '碱性磷酸酶'},
            'GGT': {'standard_code': '2307-6', 'standard_name': 'Gamma-glutamyltransferase', 'category': '生化', 'chinese_name': '谷氨酰转肽酶'},
            'TBIL': {'standard_code': '1975-2', 'standard_name': 'Bilirubin.total', 'category': '生化', 'chinese_name': '总胆红素'},
            'DBIL': {'standard_code': '1976-0', 'standard_name': 'Bilirubin.direct', 'category': '生化', 'chinese_name': '直接胆红素'},

            # 肾功能
            'CREA': {'standard_code': '2160-0', 'standard_name': 'Creatinine', 'category': '生化', 'chinese_name': '肌酐'},
            'BUN': {'standard_code': '3094-0', 'standard_name': 'Urea nitrogen', 'category': '生化', 'chinese_name': '尿素氮'},
            'UA': {'standard_code': '2484-4', 'standard_name': 'Uric acid', 'category': '生化', 'chinese_name': '尿酸'},

            # 血脂
            'TC': {'standard_code': '2093-3', 'standard_name': 'Cholesterol.total', 'category': '生化', 'chinese_name': '总胆固醇'},
            'TG': {'standard_code': '2571-8', 'standard_name': 'Triglyceride', 'category': '生化', 'chinese_name': '甘油三酯'},
            'HDL': {'standard_code': '2085-9', 'standard_name': 'Cholesterol in HDL', 'category': '生化', 'chinese_name': '高密度脂蛋白'},
            'LDL': {'standard_code': '2089-1', 'standard_name': 'Cholesterol in LDL', 'category': '生化', 'chinese_name': '低密度脂蛋白'},

            # 电解质
            'K': {'standard_code': '2823-3', 'standard_name': 'Potassium', 'category': '电解质', 'chinese_name': '钾'},
            'NA': {'standard_code': '2951-2', 'standard_name': 'Sodium', 'category': '电解质', 'chinese_name': '钠'},
            'CL': {'standard_code': '2075-0', 'standard_name': 'Chloride', 'category': '电解质', 'chinese_name': '氯'},
            'CA': {'standard_code': '17861-6', 'standard_name': 'Calcium', 'category': '电解质', 'chinese_name': '钙'},
            'MG': {'standard_code': '19123-9', 'standard_name': 'Magnesium', 'category': '电解质', 'chinese_name': '镁'},

            # 血常规
            'WBC': {'standard_code': '6690-2', 'standard_name': 'Leukocytes', 'category': '血液', 'chinese_name': '白细胞'},
            'RBC': {'standard_code': '789-8', 'standard_name': 'Erythrocytes', 'category': '血液', 'chinese_name': '红细胞'},
            'HGB': {'standard_code': '718-7', 'standard_name': 'Hemoglobin', 'category': '血液', 'chinese_name': '血红蛋白'},
            'HCT': {'standard_code': '4544-3', 'standard_name': 'Hematocrit', 'category': '血液', 'chinese_name': '红细胞比积'},
            'PLT': {'standard_code': '777-3', 'standard_name': 'Platelets', 'category': '血液', 'chinese_name': '血小板'},

            # 凝血
            'PT': {'standard_code': '3473-6', 'standard_name': 'Prothrombin time', 'category': '凝血', 'chinese_name': '凝血酶原时间'},
            'APTT': {'standard_code': '3173-2', 'standard_name': 'Activated partial thromboplastin time', 'category': '凝血', 'chinese_name': '活化部分凝血活酶时间'},
            'FIB': {'standard_code': '49134-7', 'standard_name': 'Fibrinogen', 'category': '凝血', 'chinese_name': '纤维蛋白原'},
            'DD': {'standard_code': '430936009', 'standard_name': 'D-dimer', 'category': '凝血', 'chinese_name': 'D-二聚体'},

            # 炎症
            'CRP': {'standard_code': '1988-5', 'standard_name': 'C-reactive protein', 'category': '炎症', 'chinese_name': 'C反应蛋白'},
            'PCT': {'standard_code': '75244-6', 'standard_name': 'Procalcitonin', 'category': '炎症', 'chinese_name': '降钙素原'},
            'ESR': {'standard_code': '4537-7', 'standard_name': 'Erythrocyte sedimentation rate', 'category': '炎症', 'chinese_name': '红细胞沉降率'},

            # 心肌
            'CK_MB': {'standard_code': '76486-3', 'standard_name': 'Creatine kinase MB', 'category': '心肌', 'chinese_name': '肌酸激酶MB'},
            'TNT': {'standard_code': '6598-7', 'standard_name': 'Troponin T', 'category': '心肌', 'chinese_name': '肌钙蛋白T'},
            'MYO': {'standard_code': '30166-0', 'standard_name': 'Myoglobin', 'category': '心肌', 'chinese_name': '肌红蛋白'},
            'NT_proBNP': {'standard_code': '33762-6', 'standard_name': 'NT-proBNP', 'category': '心肌', 'chinese_name': 'N末端B型利钠肽前体'},

            # 糖化
            'HbA1c': {'standard_code': '4548-4', 'standard_name': 'Hemoglobin A1c', 'category': '代谢', 'chinese_name': '糖化血红蛋白'},
        }
    }

    # 构建反向映射
    data['standard_to_local'] = {}
    for local_code, info in data['local_to_standard'].items():
        std_code = info['standard_code']
        data['standard_to_local'][std_code] = {
            'local_code': local_code,
            'local_name': info.get('chinese_name', info['standard_name']),
            'category': info['category'],
        }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"主数据映射文件已创建: {output_file}")


if __name__ == '__main__':
    # 创建默认映射文件
    create_default_mapping_file()