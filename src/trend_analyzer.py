"""
趋势分析引擎 - 检验指标时间序列趋势分析
"""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from enum import Enum
import math

from data_models import TestRecord, TestResultSet
from exceptions import TrendAnalysisError


class TrendDirection(str, Enum):
    """趋势方向"""
    UP = "up"         # 上升
    DOWN = "down"     # 下降
    STABLE = "stable"  # 平稳
    FLUCTUATE = "fluctuate"  # 波动


@dataclass
class InflexionPoint:
    """拐点"""
    index: int
    sample_time: datetime
    value: float
    description: str


@dataclass
class TrendSummary:
    """趋势摘要"""
    test_code: str
    test_name: str
    direction: TrendDirection
    slope: float  # 斜率（单位时间变化量）
    change_rate: float  # 变化率（百分比）
    inflexion_points: List[InflexionPoint]
    start_value: float
    end_value: float
    min_value: float
    max_value: float
    avg_value: float
    std_dev: float
    record_count: int
    description: str = ""

    def to_dict(self) -> Dict:
        return {
            'test_code': self.test_code,
            'test_name': self.test_name,
            'direction': self.direction.value,
            'slope': round(self.slope, 4),
            'change_rate': round(self.change_rate, 2),
            'inflexion_points': [
                {
                    'index': p.index,
                    'sample_time': p.sample_time.isoformat(),
                    'value': p.value,
                    'description': p.description
                }
                for p in self.inflexion_points
            ],
            'start_value': self.start_value,
            'end_value': self.end_value,
            'min_value': self.min_value,
            'max_value': self.max_value,
            'avg_value': round(self.avg_value, 2),
            'std_dev': round(self.std_dev, 2),
            'record_count': self.record_count,
            'description': self.description,
        }


class TrendAnalyzer:
    """趋势分析器"""

    def __init__(self, std_dev_threshold: float = 2.0, slope_threshold: float = 0.01):
        """
        Args:
            std_dev_threshold: 拐点检测标准差倍数（超过此倍数视为拐点）
            slope_threshold: 斜率阈值（用于判断平稳）
        """
        self.std_dev_threshold = std_dev_threshold
        self.slope_threshold = slope_threshold

    def analyze(self, result_set: TestResultSet, test_code: str) -> Optional[TrendSummary]:
        """分析指定检验项目的趋势"""
        records = result_set.get_records_by_code(test_code)

        if len(records) < 2:
            return None

        # 按时间排序
        sorted_records = sorted(records, key=lambda r: r.sample_time)

        # 提取数值序列
        values = [r.result_value for r in sorted_records]
        times = [r.sample_time for r in sorted_records]

        # 计算统计量
        avg_value = sum(values) / len(values)
        std_dev = self._calculate_std_dev(values, avg_value)
        min_value = min(values)
        max_value = max(values)
        start_value = values[0]
        end_value = values[-1]

        # 计算斜率
        slope = self.detect_slope(values, times)

        # 计算变化率
        change_rate = self.detect_change_rate(start_value, end_value)

        # 判断趋势方向
        direction = self._determine_direction(slope, change_rate, std_dev, values)

        # 检测拐点
        inflexion_points = self.detect_inflexion_point(values, times, avg_value, std_dev)

        # 生成描述
        description = self._generate_description(direction, slope, change_rate, len(values))

        return TrendSummary(
            test_code=test_code,
            test_name=sorted_records[0].test_name,
            direction=direction,
            slope=slope,
            change_rate=change_rate,
            inflexion_points=inflexion_points,
            start_value=start_value,
            end_value=end_value,
            min_value=min_value,
            max_value=max_value,
            avg_value=avg_value,
            std_dev=std_dev,
            record_count=len(records),
            description=description,
        )

    def analyze_all(self, result_set: TestResultSet) -> List[TrendSummary]:
        """分析所有检验项目"""
        try:
            summaries = []
            for test_code in result_set.test_codes:
                summary = self.analyze(result_set, test_code)
                if summary:
                    summaries.append(summary)
            return summaries
        except Exception as e:
            raise TrendAnalysisError(
                message="趋势分析过程发生错误",
                detail=str(e)
            )

    def detect_slope(self, values: List[float], times: List[datetime]) -> float:
        """
        计算线性回归斜率

        使用最小二乘法计算斜率：
        slope = Σ((xi - x̄)(yi - ȳ)) / Σ((xi - x̄)²)

        Returns:
            float: 斜率（单位时间变化量）
        """
        n = len(values)
        if n < 2:
            return 0.0

        # 计算时间序列的数值索引（用于简化计算）
        x_indices = list(range(n))
        x_mean = sum(x_indices) / n
        y_mean = sum(values) / n

        numerator = sum((x_indices[i] - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((x_indices[i] - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return 0.0

        # 将斜率转换为实际时间单位（每天的变化量）
        # 假设索引间隔为1天（简化处理）
        slope_per_index = numerator / denominator

        # 计算平均时间间隔（天）
        if n >= 2:
            total_days = (times[-1] - times[0]).total_seconds() / 86400
            days_per_index = total_days / (n - 1) if n > 1 else 1
            return slope_per_index * days_per_index

        return slope_per_index

    def detect_change_rate(self, start_value: float, end_value: float) -> float:
        """
        计算环比增长率

        Returns:
            float: 变化率（百分比），如 20.0 表示增长 20%
        """
        if start_value == 0:
            if end_value == 0:
                return 0.0
            return 100.0 if end_value > 0 else -100.0

        return ((end_value - start_value) / abs(start_value)) * 100

    def detect_inflexion_point(
        self,
        values: List[float],
        times: List[datetime],
        avg_value: float,
        std_dev: float
    ) -> List[InflexionPoint]:
        """
        检测异常拐点（超过2倍标准差）

        Returns:
            List[InflexionPoint]: 拐点列表
        """
        if len(values) < 3 or std_dev == 0:
            return []

        inflexion_points = []
        threshold = self.std_dev_threshold * std_dev

        for i, (value, time) in enumerate(zip(values, times)):
            deviation = abs(value - avg_value)

            if deviation > threshold:
                # 判断是高点还是低点
                if value > avg_value:
                    desc = f"高于均值 {deviation:.2f}（超过 {self.std_dev_threshold} 倍标准差）"
                else:
                    desc = f"低于均值 {deviation:.2f}（超过 {self.std_dev_threshold} 倍标准差）"

                inflexion_points.append(InflexionPoint(
                    index=i,
                    sample_time=time,
                    value=value,
                    description=desc
                ))

        return inflexion_points

    def _calculate_std_dev(self, values: List[float], mean: float) -> float:
        """计算标准差"""
        if len(values) < 2:
            return 0.0

        variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
        return math.sqrt(variance)

    def _determine_direction(
        self,
        slope: float,
        change_rate: float,
        std_dev: float,
        values: List[float]
    ) -> TrendDirection:
        """判断趋势方向"""
        # 如果标准差较大，说明波动较大
        mean = sum(values) / len(values)
        if mean != 0:
            cv = std_dev / abs(mean)  # 变异系数
            if cv > 0.3:  # 变异系数大于30%视为波动
                return TrendDirection.FLUCTUATE

        # 根据斜率和变化率判断
        if abs(slope) < self.slope_threshold and abs(change_rate) < 10:
            return TrendDirection.STABLE

        if slope > 0:
            return TrendDirection.UP
        else:
            return TrendDirection.DOWN

    def _generate_description(
        self,
        direction: TrendDirection,
        slope: float,
        change_rate: float,
        record_count: int
    ) -> str:
        """生成趋势描述"""
        direction_text = {
            TrendDirection.UP: "呈上升趋势",
            TrendDirection.DOWN: "呈下降趋势",
            TrendDirection.STABLE: "保持平稳",
            TrendDirection.FLUCTUATE: "波动较大"
        }

        change_text = "上升" if change_rate > 0 else "下降" if change_rate < 0 else "无明显变化"
        rate_text = f"{abs(change_rate):.1f}%" if change_rate != 0 else "无明显变化"

        return f"共 {record_count} 次检验记录，{direction_text.get(direction, '')}，整体{change_text} {rate_text}，日均变化 {abs(slope):.4f}"


class MultiTrendComparator:
    """多指标趋势对比器"""

    def __init__(self):
        self.analyzer = TrendAnalyzer()

    def compare(
        self,
        result_set: TestResultSet,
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

    def generate_echarts_config(
        self,
        comparisons: Dict,
        normalized: bool = True
    ) -> Dict:
        """
        生成 ECharts 多线对比图配置

        Args:
            comparisons: compare() 返回的对比数据
            normalized: 是否使用归一化数据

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
                'text': '多指标趋势对比',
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
    # 测试趋势分析
    from datetime import datetime, timedelta
    from data_models import TestRecord, TestResultSet

    # 创建测试数据
    result_set = TestResultSet(patient_id='P001')

    # 血糖上升趋势
    base_value = 5.5
    for i in range(10):
        value = base_value + i * 0.5  # 逐渐上升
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

    # 分析趋势
    analyzer = TrendAnalyzer()
    summary = analyzer.analyze(result_set, 'GLU')

    print(f"检验项目: {summary.test_name}")
    print(f"趋势方向: {summary.direction.value}")
    print(f"变化率: {summary.change_rate:.1f}%")
    print(f"斜率: {summary.slope:.4f}/天")
    print(f"拐点数量: {len(summary.inflexion_points)}")
    print(f"描述: {summary.description}")