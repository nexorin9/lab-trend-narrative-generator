"""
生成大规模测试数据集 - 用于性能基准测试
生成10000条模拟检验记录
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path


def generate_large_dataset(output_path: str = None, num_records: int = 10000, num_patients: int = 100):
    """生成大规模模拟数据集

    Args:
        output_path: 输出路径，默认 data/large_dataset.csv
        num_records: 总记录数
        num_patients: 患者数量
    """
    if output_path is None:
        output_path = Path(__file__).parent.parent / "data" / "large_dataset.csv"
    else:
        output_path = Path(output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 检验项目配置
    test_items = [
        ('GLU', '血糖', 'mmol/L', '3.9-6.1'),
        ('HbA1c', '糖化血红蛋白', '%', '4.0-6.0'),
        ('CHOL', '胆固醇', 'mmol/L', '3.1-5.7'),
        ('TG', '甘油三酯', 'mmol/L', '0.4-1.8'),
        ('HDL', '高密度脂蛋白', 'mmol/L', '1.0-1.6'),
        ('LDL', '低密度脂蛋白', 'mmol/L', '0-3.4'),
        ('ALT', '谷丙转氨酶', 'U/L', '9-50'),
        ('AST', '谷草转氨酶', 'U/L', '15-40'),
        ('BUN', '尿素氮', 'mmol/L', '2.6-7.5'),
        ('Cr', '肌酐', 'μmol/L', '44-97'),
        ('UA', '尿酸', 'μmol/L', '202-416'),
        ('WBC', '白细胞', '×10⁹/L', '3.5-9.5'),
        ('RBC', '红细胞', '×10¹²/L', '4.0-5.5'),
        ('HGB', '血红蛋白', 'g/L', '130-175'),
        ('PLT', '血小板', '×10⁹/L', '125-350'),
    ]

    # 生成患者ID列表
    patient_ids = [f"P{str(i).zfill(5)}" for i in range(1, num_patients + 1)]

    # 生成记录
    records = []
    base_time = datetime(2024, 1, 1)

    for i in range(num_records):
        patient_id = random.choice(patient_ids)
        test_code, test_name, unit, ref_range = random.choice(test_items)

        # 生成采样时间（分散在一年内）
        days_offset = random.randint(0, 365)
        hours_offset = random.randint(0, 23)
        sample_time = base_time + timedelta(days=days_offset, hours=hours_offset)

        # 报告时间（采样后1-4小时）
        report_time = sample_time + timedelta(hours=random.randint(1, 4))

        # 解析参考范围
        try:
            ref_parts = ref_range.split('-')
            ref_low = float(ref_parts[0])
            ref_high = float(ref_parts[1]) if len(ref_parts) > 1 else ref_low
        except:
            ref_low, ref_high = 0, 100

        # 生成结果值（80%正常，20%异常）
        if random.random() < 0.8:
            # 正常值
            result_value = round(random.uniform(ref_low * 0.8, ref_high * 1.2), 2)
            is_abnormal = 'False'
        else:
            # 异常值
            if random.random() < 0.5:
                result_value = round(ref_low * random.uniform(0.5, 0.9), 2)
            else:
                result_value = round(ref_high * random.uniform(1.1, 1.5), 2)
            is_abnormal = 'True'

        records.append([
            patient_id,
            test_code,
            test_name,
            str(result_value),
            unit,
            ref_range,
            is_abnormal,
            sample_time.strftime('%Y-%m-%d %H:%M:%S'),
            report_time.strftime('%Y-%m-%d %H:%M:%S'),
        ])

    # 写入CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'PatientID', 'TestCode', 'TestName', 'ResultValue',
            'Unit', 'ReferenceRange', 'IsAbnormal', 'SampleTime', 'ReportTime'
        ])
        writer.writerows(records)

    print(f"生成数据集: {output_path}")
    print(f"总记录数: {num_records}")
    print(f"患者数: {num_patients}")
    print(f"检验项目数: {len(test_items)}")
    return str(output_path)


def generate_patient_dataset(output_path: str = None, num_records: int = 500):
    """生成单个患者的大规模历史记录（用于单患者性能测试）"""
    if output_path is None:
        output_path = Path(__file__).parent.parent / "data" / "single_patient_large.csv"
    else:
        output_path = Path(output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    patient_id = "P99999"  # 专用测试患者

    test_items = [
        ('GLU', '血糖', 'mmol/L', '3.9-6.1', 5.5, 1.5),
        ('HbA1c', '糖化血红蛋白', '%', '4.0-6.0', 5.5, 0.8),
        ('CHOL', '胆固醇', 'mmol/L', '3.1-5.7', 4.5, 1.0),
        ('TG', '甘油三酯', 'mmol/L', '0.4-1.8', 1.2, 0.5),
        ('ALT', '谷丙转氨酶', 'U/L', '9-50', 30, 15),
        ('AST', '谷草转氨酶', 'U/L', '15-40', 28, 10),
        ('BUN', '尿素氮', 'mmol/L', '2.6-7.5', 5.5, 2.0),
        ('Cr', '肌酐', 'μmol/L', '44-97', 70, 25),
    ]

    records = []
    base_time = datetime(2024, 1, 1)

    for i in range(num_records):
        test_code, test_name, unit, ref_range, base_val, variation = random.choice(test_items)

        # 时间递增（每天2-3条记录）
        days_offset = i // 2
        hours_offset = 8 if i % 2 == 0 else 14
        sample_time = base_time + timedelta(days=days_offset, hours=hours_offset)
        report_time = sample_time + timedelta(hours=2)

        # 围绕基准值波动
        result_value = round(base_val + random.uniform(-variation, variation), 2)
        is_abnormal = 'True' if result_value < float(ref_range.split('-')[0]) or result_value > float(ref_range.split('-')[1]) else 'False'

        records.append([
            patient_id,
            test_code,
            test_name,
            str(result_value),
            unit,
            ref_range,
            is_abnormal,
            sample_time.strftime('%Y-%m-%d %H:%M:%S'),
            report_time.strftime('%Y-%m-%d %H:%M:%S'),
        ])

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'PatientID', 'TestCode', 'TestName', 'ResultValue',
            'Unit', 'ReferenceRange', 'IsAbnormal', 'SampleTime', 'ReportTime'
        ])
        writer.writerows(records)

    print(f"生成单患者数据集: {output_path}")
    print(f"患者ID: {patient_id}")
    print(f"记录数: {num_records}")
    return str(output_path)


if __name__ == '__main__':
    # 生成大规模数据集
    generate_large_dataset()
    generate_patient_dataset()
    print("数据集生成完成")