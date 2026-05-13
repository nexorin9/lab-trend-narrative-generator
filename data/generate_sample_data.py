#!/usr/bin/env python3
"""
示例数据生成器 - 生成模拟检验历史数据用于演示和测试
"""
import csv
import os
from datetime import datetime, timedelta
import random
import json

# 输出目录
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
BATCH_DIR = os.path.join(OUTPUT_DIR, "sample_batch")


def generate_base_datetime():
    """生成基础日期时间（固定用于测试重现性）"""
    return datetime(2025, 1, 15, 8, 0, 0)


def generate_sample_patient_records(patient_id: str, days: int = 90,
                                    has_contradictions: bool = False) -> list:
    """
    生成单个患者的检验历史记录

    Args:
        patient_id: 患者ID
        days: 时间跨度（天）
        has_contradictions: 是否包含矛盾样本

    Returns:
        检验记录列表
    """
    base_time = generate_base_datetime()
    records = []

    # 定义检验项目（与master_test_codes.json对应）
    test_items = [
        {"code": "GLU_B", "name": "血糖", "unit": "mmol/L", "ref": "3.9-6.1",
         "normal_range": (4.5, 5.8), "critical_low": 2.8, "critical_high": 16.0},
        {"code": "ALT", "name": "丙氨酸氨基转移酶", "unit": "U/L", "ref": "9-50",
         "normal_range": (20, 40), "critical_low": 5, "critical_high": 500},
        {"code": "AST", "name": "天门冬氨酸氨基转移酶", "unit": "U/L", "ref": "15-40",
         "normal_range": (20, 35), "critical_low": 5, "critical_high": 500},
        {"code": "CREA", "name": "肌酐", "unit": "μmol/L", "ref": "44-97",
         "normal_range": (60, 85), "critical_low": 30, "critical_high": 700},
        {"code": "BUN", "name": "尿素氮", "unit": "mmol/L", "ref": "2.6-7.5",
         "normal_range": (4.5, 6.5), "critical_low": 1.5, "critical_high": 35},
        {"code": "HGB", "name": "血红蛋白", "unit": "g/L", "ref": "130-175",
         "normal_range": (130, 160), "critical_low": 60, "critical_high": 200},
        {"code": "WBC", "name": "白细胞", "unit": "×10⁹/L", "ref": "3.5-9.5",
         "normal_range": (5.0, 8.5), "critical_low": 1.5, "critical_high": 30},
        {"code": "PLT", "name": "血小板", "unit": "×10⁹/L", "ref": "125-350",
         "normal_range": (180, 280), "critical_low": 30, "critical_high": 800},
        {"code": "K", "name": "钾", "unit": "mmol/L", "ref": "3.5-5.3",
         "normal_range": (3.8, 4.8), "critical_low": 2.5, "critical_high": 6.5},
        {"code": "NA", "name": "钠", "unit": "mmol/L", "ref": "137-147",
         "normal_range": (140, 145), "critical_low": 120, "critical_high": 160},
    ]

    # 生成检查次数（每3-7天一次）
    num_visits = max(5, days // 6)
    visit_interval = days / num_visits

    for visit_idx in range(num_visits):
        # 计算访问时间
        visit_time = base_time + timedelta(days=int(visit_idx * visit_interval))
        visit_time = visit_time.replace(hour=8, minute=0, second=0)

        # 样本时间（早于报告时间）
        sample_time = visit_time - timedelta(minutes=random.choice([15, 30, 45, 60]))
        report_time = visit_time + timedelta(minutes=random.choice([30, 45, 60, 90]))

        for item in test_items:
            # 随机决定是否包含该项目（80%概率）
            if random.random() > 0.8:
                continue

            # 生成正常值或异常值
            if has_contradictions and visit_idx == num_visits // 2:
                # 注入矛盾：糖尿病患者血糖异常低（数值矛盾）
                if item["code"] == "GLU_B":
                    result_value = round(random.uniform(2.0, 2.7), 1)
                    is_abnormal = True
                    abnormal_flag = "L"
                # 注入矛盾：时间矛盾（报告时间早于采样时间）
                elif item["code"] == "ALT" and visit_idx == num_visits // 2:
                    result_value = round(random.uniform(*item["normal_range"]), 1)
                    # 反转时间关系（报告时间早于采样时间）
                    sample_time_矛盾 = visit_time + timedelta(minutes=30)
                    report_time_矛盾 = visit_time
                    is_abnormal = False
                    abnormal_flag = None
                    records.append({
                        "PatientID": patient_id,
                        "TestCode": item["code"],
                        "TestName": item["name"],
                        "ResultValue": result_value,
                        "Unit": item["unit"],
                        "ReferenceRange": item["ref"],
                        "IsAbnormal": is_abnormal,
                        "AbnormalFlag": abnormal_flag,
                        "SampleTime": sample_time_矛盾.strftime("%Y-%m-%d %H:%M:%S"),
                        "ReportTime": report_time_矛盾.strftime("%Y-%m-%d %H:%M:%S"),
                        "OrderIndex": visit_idx
                    })
                    continue
                else:
                    result_value = round(random.uniform(*item["normal_range"]), 1)
                    is_abnormal = False
                    abnormal_flag = None
            else:
                # 正常趋势 + 随机波动
                base_value = random.uniform(*item["normal_range"])
                # 添加趋势（略微上升或下降）
                trend = (visit_idx - num_visits / 2) * random.uniform(0.01, 0.05)
                result_value = round(base_value + trend, 1)
                is_abnormal = result_value < item["critical_low"] or result_value > item["critical_high"]
                abnormal_flag = "H" if result_value > item["normal_range"][1] else ("L" if result_value < item["normal_range"][0] else None)

            records.append({
                "PatientID": patient_id,
                "TestCode": item["code"],
                "TestName": item["name"],
                "ResultValue": result_value,
                "Unit": item["unit"],
                "ReferenceRange": item["ref"],
                "IsAbnormal": is_abnormal,
                "AbnormalFlag": abnormal_flag,
                "SampleTime": sample_time.strftime("%Y-%m-%d %H:%M:%S"),
                "ReportTime": report_time.strftime("%Y-%m-%d %H:%M:%S"),
                "OrderIndex": visit_idx
            })

    return records


def add_contradictions(records: list) -> list:
    """
    添加矛盾样本到记录中

    矛盾类型：
    1. 数值矛盾：糖尿病患者连续低血糖
    2. 逻辑矛盾：血小板极低但无处理医嘱（模拟）
    3. 参考范围违背：指标持续异常但无临床处理
    4. 时间矛盾：报告时间早于采样时间
    """
    if not records:
        return records

    # 时间矛盾注入（已在generate_sample_patient_records中处理）
    # 这里可以添加更多矛盾逻辑

    return records


def add_trend_patterns(records: list) -> list:
    """
    添加趋势样本：上升、下降、波动
    """
    return records


def save_to_csv(records: list, filepath: str) -> None:
    """保存记录到CSV文件"""
    if not records:
        # 创建空文件（带表头）
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                "PatientID", "TestCode", "TestName", "ResultValue", "Unit",
                "ReferenceRange", "IsAbnormal", "AbnormalFlag", "SampleTime",
                "ReportTime", "OrderIndex"
            ])
            writer.writeheader()
        return

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            "PatientID", "TestCode", "TestName", "ResultValue", "Unit",
            "ReferenceRange", "IsAbnormal", "AbnormalFlag", "SampleTime",
            "ReportTime", "OrderIndex"
        ])
        writer.writeheader()
        writer.writerows(records)

    print(f"已生成: {filepath} ({len(records)} 条记录)")


def create_batch_data():
    """创建批量测试数据"""
    os.makedirs(BATCH_DIR, exist_ok=True)

    batch_patients = [
        ("P002", "张伟", 90, False),
        ("P003", "李娜", 60, True),  # 含矛盾
        ("P004", "王芳", 45, False),
        ("P005", "刘强", 75, True),   # 含矛盾
        ("P006", "陈静", 30, False),
        ("P007", "赵磊", 90, True),   # 含矛盾
        ("P008", "孙华", 60, False),
        ("P009", "周敏", 45, True),   # 含矛盾
        ("P010", "吴涛", 75, False),
    ]

    for patient_id, name, days, has_contradictions in batch_patients:
        records = generate_sample_patient_records(patient_id, days, has_contradictions)
        filepath = os.path.join(BATCH_DIR, f"{patient_id}_records.csv")
        save_to_csv(records, filepath)


def main():
    """主函数"""
    print("=" * 50)
    print("检验报告示例数据生成器")
    print("=" * 50)

    # 生成患者001（正常样本，无矛盾）
    print("\n[1] 生成患者001（正常样本）...")
    records_001 = generate_sample_patient_records("P001", days=90, has_contradictions=False)
    filepath_001 = os.path.join(OUTPUT_DIR, "sample_patient_001.csv")
    save_to_csv(records_001, filepath_001)

    # 生成患者002（含矛盾样本）
    print("\n[2] 生成患者002（含矛盾样本）...")
    records_002 = generate_sample_patient_records("P001", days=90, has_contradictions=True)
    # 重新生成真正有矛盾的患者ID
    records_002 = generate_sample_patient_records("P002", days=90, has_contradictions=True)
    filepath_002 = os.path.join(OUTPUT_DIR, "sample_patient_002.csv")
    save_to_csv(records_002, filepath_002)

    # 生成批量测试数据
    print("\n[3] 生成批量测试数据...")
    create_batch_data()

    print("\n" + "=" * 50)
    print("示例数据生成完成！")
    print(f"  - 正常样本: {filepath_001}")
    print(f"  - 矛盾样本: {filepath_002}")
    print(f"  - 批量数据: {BATCH_DIR}/")
    print("=" * 50)


if __name__ == "__main__":
    main()