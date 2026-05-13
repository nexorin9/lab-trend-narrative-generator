"""
多指标趋势对比器 - 支持多指标趋势对比和自定义时间窗口
"""
from datetime import datetime
from typing import List, Dict, Optional, Tuple

from trend_analyzer import TrendAnalyzer, TrendSummary, TrendDirection


class MultiTrendComparator:
    """多指标趋势对比器"""

    def __init__(self, std_dev_threshold: float = 2.0, slope_threshold: float = 0.01):
        """
        Args:
            std_dev_threshold: 拐点检测标准差倍数
            slope_threshold: 斜率阈值
        """
        self.analyzer = TrendAnalyzer(std_dev_threshold, slope_threshold)

    def compare_multiple_tests(
        self,
        result_set,
        test_codes: List[str],
        normalize: bool = True
    ) -> Dict:
        """
        对比多个指标的趋势

        Args:
            result_set: 检验结果集
            test_codes: 要对比的检验项目编码列表
            normalize: 是否归一化到 0-100

        Returns:
            Dict: 包含各指标趋势摘要和归一化数据
        """
        from data_models import TestResultSet

        comparisons = {}

        for code in test_codes:
            summary = self.analyzer.analyze(result_set, code)
            if summary:
                comparisons[code] = {
                    'summary': summary.to_dict(),
                    'original_values': [],
                    'normalized_values': []
                }

                records = result_set.get_records_by_code(code)
                sorted_records = sorted(records, key=lambda r: r.sample_time)

                min_val = summary.min_value
                max_val = summary.max_value
                range_val = max_val - min_val if max_val != min_val else 1

                for record in sorted_records:
                    original = {
                        'sample_time': record.sample_time.isoformat(),
                        'value': record.result_value,
                    }
                    comparisons[code]['original_values'].append(original)

                    # 归一化到 0-100
                    normalized = {
                        'sample_time': record.sample_time.isoformat(),
                        'value': ((record.result_value - min_val) / range_val) * 100
                    }
                    comparisons[code]['normalized_values'].append(normalized)

        return comparisons

    def filter_by_time_window(
        self,
        result_set,
        test_codes: List[str],
        start_time: datetime,
        end_time: datetime
    ):
        """
        按时间窗口筛选数据

        Args:
            result_set: 检验结果集
            test_codes: 检验项目编码列表
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            筛选后的数据
        """
        from data_models import TestResultSet

        filtered_set = TestResultSet(patient_id=result_set.patient_id)

        for record in result_set.records:
            if record.test_code in test_codes:
                if start_time <= record.sample_time <= end_time:
                    filtered_set.add_record(record)

        return filtered_set

    def compare_with_time_window(
        self,
        result_set,
        test_codes: List[str],
        start_time: datetime,
        end_time: datetime,
        normalize: bool = True
    ) -> Dict:
        """
        带时间窗口的多指标对比

        Args:
            result_set: 检验结果集
            test_codes: 要对比的检验项目编码列表
            start_time: 开始时间
            end_time: 结束时间
            normalize: 是否归一化

        Returns:
            Dict: 筛选后的多指标对比结果
        """
        filtered_set = self.filter_by_time_window(result_set, test_codes, start_time, end_time)
        return self.compare_multiple_tests(filtered_set, test_codes, normalize)

    def generate_echarts_config(
        self,
        comparisons: Dict,
        normalized: bool = True,
        title: str = "多指标趋势对比"
    ) -> Dict:
        """
        生成 ECharts 多线对比图配置

        Args:
            comparisons: compare_multiple_tests() 返回的对比数据
            normalized: 是否使用归一化数据
            title: 图表标题

        Returns:
            Dict: ECharts 配置
        """
        series = []
        x_data = set()

        test_names = {}  # code -> name

        for code, data in comparisons.items():
            test_names[code] = data['summary']['test_name']
            values = data['normalized_values'] if normalized else data['original_values']

            for point in values:
                x_data.add(point['sample_time'])

        x_data = sorted(list(x_data))

        for code, data in comparisons.items():
            values = data['normalized_values'] if normalized else data['original_values']
            y_data = []

            # 创建时间到值的映射
            value_map = {p['sample_time']: p['value'] for p in values}

            for time in x_data:
                y_data.append(value_map.get(time, None))

            series.append({
                'name': test_names[code],
                'type': 'line',
                'data': y_data,
                'smooth': True,
                'connectNulls': True,
            })

        return {
            'title': {
                'text': title,
                'left': 'center'
            },
            'legend': {
                'data': [test_names[code] for code in comparisons.keys()],
                'bottom': 10
            },
            'xAxis': {
                'type': 'category',
                'data': x_data,
                'boundaryGap': False
            },
            'yAxis': {
                'type': 'value',
                'name': '归一化值' if normalized else '原始值',
                'min': 0 if normalized else None,
                'max': 100 if normalized else None
            },
            'tooltip': {
                'trigger': 'axis'
            },
            'series': series
        }


if __name__ == '__main__':
    # 测试多指标趋势对比
    from datetime import datetime, timedelta
    from data_models import TestRecord, TestResultSet

    # 创建测试数据
    result_set = TestResultSet(patient_id='P001')

    # 血糖上升趋势
    base_glucose = 5.5
    for i in range(10):
        value = base_glucose + i * 0.5
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='GLU',
            test_name='血糖',
            result_value=value,
            unit='mmol/L',
            reference_range='3.9-6.1',
            is_abnormal=value > 6.1,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    # 胆固醇下降趋势
    base_chol = 6.0
    for i in range(10):
        value = base_chol - i * 0.3
        result_set.add_record(TestRecord(
            patient_id='P001',
            test_code='CHOL',
            test_name='胆固醇',
            result_value=value,
            unit='mmol/L',
            reference_range='<5.2',
            is_abnormal=value >= 5.2,
            sample_time=datetime(2024, 1, 1) + timedelta(days=i),
            report_time=datetime(2024, 1, 1) + timedelta(days=i, hours=2),
            order_index=i
        ))

    # 测试对比
    comparator = MultiTrendComparator()
    comparisons = comparator.compare_multiple_tests(result_set, ['GLU', 'CHOL'], normalize=True)

    print("=== 多指标趋势对比结果 ===")
    for code, data in comparisons.items():
        summary = data['summary']
        print(f"\n{summary['test_name']} ({code}):")
        print(f"  趋势方向: {summary['direction']}")
        print(f"  变化率: {summary['change_rate']}%")
        print(f"  斜率: {summary['slope']}/天")

    # 生成 ECharts 配置
    config = comparator.generate_echarts_config(comparisons, normalize=True)
    print("\n=== ECharts 配置已生成 ===")
    print(f"图例: {config['legend']['data']}")
    print(f"系列数: {len(config['series'])}")