"""
报告生成器 - 生成 HTML 报告，集成矛盾点表格和 ECharts 趋势图
支持多格式导出：HTML、PDF、Excel、JSON
"""
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from jinja2 import Environment, FileSystemLoader, exceptions
import json

from data_models import TestResultSet
from contradiction_engine import ContradictionEngine, Contradiction
from trend_analyzer import TrendAnalyzer, TrendSummary
from exceptions import ReportGenerationError

# 可选依赖检查
try:
    from weasyprint import HTML as WeasyHTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


# 模板目录（相对于项目根目录）
TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


class ReportGenerator:
    """报告生成器"""

    def __init__(self, template_dir: Optional[Path] = None):
        """
        Args:
            template_dir: 模板目录路径
        """
        self.template_dir = template_dir or TEMPLATE_DIR
        self._env = None

    @property
    def env(self) -> Environment:
        """获取 Jinja2 环境（延迟初始化）"""
        if self._env is None:
            self._env = Environment(
                loader=FileSystemLoader(str(self.template_dir)),
                autoescape=True
            )
        return self._env

    def generate_html_report(
        self,
        result_set: TestResultSet,
        contradictions: List[Contradiction],
        trend_summaries: List[TrendSummary],
        output_path: Optional[Path] = None,
        narrative: Optional[str] = None,
        trend_narrative: Optional[str] = None,
    ) -> str:
        """
        生成 HTML 报告

        Args:
            result_set: 检验结果集
            contradictions: 矛盾点列表
            trend_summaries: 趋势摘要列表
            output_path: 输出文件路径（可选）
            narrative: AI 叙事摘要
            trend_narrative: 趋势分析摘要

        Returns:
            str: 渲染后的 HTML 字符串
        """
        try:
            template = self.env.get_template("report.html")
        except exceptions.TemplateNotFound:
            raise ReportGenerationError(
                message="找不到模板文件 report.html",
                detail=f"模板目录: {self.template_dir}"
            )

        # 准备矛盾点表格数据
        contradictions_data = self.render_contradiction_table(contradictions)

        # 生成趋势图配置
        chart_data = self.render_trend_chart(result_set, trend_summaries)

        # 计算统计信息
        time_range = self._calc_time_range(result_set)
        severe_count = sum(1 for c in contradictions if c.severity.value in ['high', 'HIGH'])
        abnormal_count = sum(1 for r in result_set.records if r.is_abnormal)
        trend_alert_count = sum(1 for s in trend_summaries if s.direction.value in ['up', 'down'] and s.record_count >= 3)

        # 渲染数据
        report_data = {
            "patient_id": result_set.patient_id,
            "report_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "record_count": result_set.record_count,
            "time_range": time_range,
            "contradiction_count": len(contradictions),
            "severe_count": severe_count,
            "abnormal_count": abnormal_count,
            "trend_alert_count": trend_alert_count,
            "contradictions": contradictions_data,
            "narrative": narrative or "",
            "trend_narrative": trend_narrative or "",
            "chart_data": chart_data,
        }

        html_content = template.render(**report_data)

        # 如果指定了输出路径，保存文件
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(html_content, encoding="utf-8")

        return html_content

    def render_contradiction_table(self, contradictions: List[Contradiction]) -> List[Dict[str, Any]]:
        """
        渲染矛盾点表格数据

        Args:
            contradictions: 矛盾点列表

        Returns:
            List[Dict]: 矛盾点表格数据
        """
        type_color_map = {
            "numerical": "danger",
            "logical": "warning",
            "reference_range": "warning",
            "temporal": "info",
        }

        severity_color_map = {
            "high": "danger",
            "medium": "warning",
            "low": "info",
            "info": "success",
        }

        result = []
        for c in contradictions:
            # 获取涉及记录的时间（简化处理）
            time_str = ""
            if c.records_involved:
                time_str = f"记录 #{', '.join(c.records_involved)}"

            result.append({
                "type": self._get_type_label(c.contradiction_type.value),
                "type_color": type_color_map.get(c.contradiction_type.value, "info"),
                "test_name": c.test_name,
                "time": time_str,
                "description": c.description,
                "severity": self._get_severity_label(c.severity.value),
                "severity_color": severity_color_map.get(c.severity.value, "info"),
            })

        return result

    def render_trend_chart(
        self,
        result_set: TestResultSet,
        trend_summaries: List[TrendSummary]
    ) -> Dict[str, Any]:
        """
        生成 ECharts 趋势图 JSON 配置

        Args:
            result_set: 检验结果集
            trend_summaries: 趋势摘要列表

        Returns:
            Dict: ECharts 配置
        """
        if not trend_summaries:
            # 如果没有趋势摘要，返回空图表配置
            return {
                "title": {"text": "检验指标趋势图", "left": "center"},
                "xAxis": {"type": "category", "data": []},
                "yAxis": {"type": "value"},
                "series": [],
                "tooltip": {"trigger": "axis"},
            }

        # 获取所有检验项目编码
        test_codes = [s.test_code for s in trend_summaries]

        # 按时间聚合所有数据点
        x_data = set()
        series_data = {}

        for test_code in test_codes:
            records = result_set.get_records_by_code(test_code)
            if not records:
                continue

            sorted_records = sorted(records, key=lambda r: r.sample_time)
            test_name = sorted_records[0].test_name
            series_data[test_code] = {
                "name": test_name,
                "data": [],
            }

            for record in sorted_records:
                time_str = record.sample_time.strftime("%Y-%m-%d")
                x_data.add(time_str)
                series_data[test_code]["data"].append({
                    "time": time_str,
                    "value": record.result_value,
                })

        # 排序时间轴
        x_data = sorted(list(x_data))

        # 构建 series
        series = []
        for test_code, data in series_data.items():
            # 创建时间到值的映射
            value_map = {p["time"]: p["value"] for p in data["data"]}

            y_data = [value_map.get(t, None) for t in x_data]

            series.append({
                "name": data["name"],
                "type": "line",
                "data": y_data,
                "smooth": True,
                "connectNulls": True,
            })

        return {
            "title": {
                "text": "检验指标趋势图",
                "left": "center"
            },
            "legend": {
                "data": [data["name"] for data in series_data.values()],
                "bottom": 10
            },
            "xAxis": {
                "type": "category",
                "data": x_data,
                "boundaryGap": False
            },
            "yAxis": {
                "type": "value",
                "name": ""
            },
            "tooltip": {
                "trigger": "axis"
            },
            "series": series
        }

    def _calc_time_range(self, result_set: TestResultSet) -> str:
        """计算时间范围"""
        if not result_set.records:
            return "无数据"

        sorted_records = result_set.get_sorted_records()
        start_time = sorted_records[0].sample_time
        end_time = sorted_records[-1].sample_time

        return f"{start_time.strftime('%Y-%m-%d')} 至 {end_time.strftime('%Y-%m-%d')}"

    def _get_type_label(self, contradiction_type: str) -> str:
        """获取矛盾类型中文标签"""
        type_labels = {
            "numerical": "数值矛盾",
            "logical": "逻辑矛盾",
            "reference_range": "参考范围违背",
            "temporal": "时间矛盾",
        }
        return type_labels.get(contradiction_type, contradiction_type)

    def _get_severity_label(self, severity: str) -> str:
        """获取严重程度中文标签"""
        severity_labels = {
            "high": "高危",
            "medium": "中危",
            "low": "低危",
            "info": "提示",
        }
        return severity_labels.get(severity, severity)

    def export_json(
        self,
        result_set: TestResultSet,
        contradictions: List[Contradiction],
        trend_summaries: List[TrendSummary],
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        导出 JSON 格式

        Args:
            result_set: 检验结果集
            contradictions: 矛盾点列表
            trend_summaries: 趋势摘要列表
            output_path: 输出文件路径（可选）

        Returns:
            Dict: JSON 数据
        """
        data = {
            "patient_id": result_set.patient_id,
            "report_time": datetime.now().isoformat(),
            "record_count": result_set.record_count,
            "time_range": self._calc_time_range(result_set),
            "test_codes": result_set.test_codes,
            "records": [r.to_dict() for r in result_set.records],
            "contradictions": [c.to_dict() for c in contradictions],
            "trends": [s.to_dict() for s in trend_summaries],
            "statistics": {
                "contradiction_count": len(contradictions),
                "severe_count": sum(1 for c in contradictions if c.severity.value == 'high'),
                "abnormal_count": sum(1 for r in result_set.records if r.is_abnormal),
                "trend_alert_count": sum(1 for s in trend_summaries if s.direction.value in ['up', 'down'] and s.record_count >= 3),
            }
        }

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        return data

    def export_excel(
        self,
        result_set: TestResultSet,
        contradictions: List[Contradiction],
        trend_summaries: List[TrendSummary],
        output_path: Optional[Path] = None,
    ) -> Optional[str]:
        """
        导出 Excel 格式

        Args:
            result_set: 检验结果集
            contradictions: 矛盾点列表
            trend_summaries: 趋势摘要列表
            output_path: 输出文件路径（可选）

        Returns:
            str: 文件路径（如果指定了 output_path）
        """
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl 未安装，请运行: pip install openpyxl")

        from openpyxl import Workbook

        wb = Workbook()
        wb.remove(wb.active)  # 删除默认 sheet

        # Sheet 1: 矛盾点汇总
        ws_contr = wb.create_sheet("矛盾点汇总")
        headers_contr = ["矛盾类型", "检验项目", "严重性", "描述", "涉及记录", "建议"]
        ws_contr.append(headers_contr)

        for c in contradictions:
            ws_contr.append([
                self._get_type_label(c.contradiction_type.value),
                c.test_name,
                self._get_severity_label(c.severity.value),
                c.description,
                ", ".join(c.records_involved),
                c.suggestion,
            ])

        # Sheet 2: 趋势分析
        ws_trend = wb.create_sheet("趋势分析")
        headers_trend = ["检验项目", "趋势方向", "变化率", "斜率", "异常拐点", "记录数", "描述"]
        ws_trend.append(headers_trend)

        for s in trend_summaries:
            ws_trend.append([
                s.test_name,
                s.direction.value,
                f"{s.change_rate:.1f}%",
                f"{s.slope:.4f}",
                ", ".join([f"{p.strftime('%Y-%m-%d')}:{p.value:.2f}" for p in s.inflexion_points]) if s.inflexion_points else "",
                s.record_count,
                s.description,
            ])

        # Sheet 3: 检验记录
        ws_records = wb.create_sheet("检验记录")
        headers_records = ["患者ID", "检验项目", "项目名称", "结果值", "单位", "参考范围", "异常", "采样时间", "报告时间"]
        ws_records.append(headers_records)

        for r in result_set.records:
            ws_records.append([
                r.patient_id,
                r.test_code,
                r.test_name,
                r.result_value,
                r.unit,
                r.reference_range,
                "是" if r.is_abnormal else "否",
                r.sample_time.strftime("%Y-%m-%d %H:%M:%S"),
                r.report_time.strftime("%Y-%m-%d %H:%M:%S"),
            ])

        # 设置列宽
        for ws in [ws_contr, ws_trend, ws_records]:
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                ws.column_dimensions[column].width = min(max_length + 2, 50)

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            wb.save(str(output_path))
            return str(output_path)

        return None

    def export_pdf(
        self,
        result_set: TestResultSet,
        contradictions: List[Contradiction],
        trend_summaries: List[TrendSummary],
        output_path: Optional[Path] = None,
        narrative: Optional[str] = None,
        trend_narrative: Optional[str] = None,
    ) -> Optional[str]:
        """
        导出 PDF 格式

        Args:
            result_set: 检验结果集
            contradictions: 矛盾点列表
            trend_summaries: 趋势摘要列表
            output_path: 输出文件路径（可选）
            narrative: AI 叙事摘要
            trend_narrative: 趋势分析摘要

        Returns:
            str: 文件路径（如果指定了 output_path）
        """
        if not WEASYPRINT_AVAILABLE:
            raise ImportError("weasyprint 未安装，请运行: pip install weasyprint")

        # 先生成 HTML
        html_content = self.generate_html_report(
            result_set=result_set,
            contradictions=contradictions,
            trend_summaries=trend_summaries,
            narrative=narrative,
            trend_narrative=trend_narrative,
        )

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            WeasyHTML(string=html_content).write_pdf(str(output_path))
            return str(output_path)

        return None


def generate_report_from_files(
    csv_path: str,
    output_path: str,
    config: Optional[Dict] = None,
) -> str:
    """
    从 CSV 文件生成报告的便捷函数

    Args:
        csv_path: CSV 文件路径
        output_path: 输出 HTML 文件路径
        config: 配置字典

    Returns:
        str: 生成的 HTML 内容
    """
    try:
        from data_importer import CSVImporter

        config = config or {}

        # 导入数据
        importer = CSVImporter()
        result_sets = importer.import_file(csv_path)

        if not result_sets:
            raise ReportGenerationError(
                message="无法导入数据",
                detail=f"CSV文件不可读或为空: {csv_path}"
            )

        result_set = result_sets[0]

        # 检测矛盾
        engine = ContradictionEngine(config.get("contradiction_config", {}))
        contradictions = engine.detect_all(result_set)

        # 分析趋势
        analyzer = TrendAnalyzer(
            std_dev_threshold=config.get("std_dev_threshold", 2.0),
            slope_threshold=config.get("slope_threshold", 0.01)
        )
        trend_summaries = analyzer.analyze_all(result_set)

        # 生成报告
        generator = ReportGenerator()
        html_content = generator.generate_html_report(
            result_set=result_set,
            contradictions=contradictions,
            trend_summaries=trend_summaries,
            output_path=output_path,
        )

        return html_content
    except ReportGenerationError:
        raise
    except Exception as e:
        raise ReportGenerationError(
            message="报告生成过程发生错误",
            detail=str(e)
        )


if __name__ == "__main__":
    # 测试报告生成
    from datetime import datetime, timedelta

    # 创建测试数据
    result_set = TestResultSet(patient_id="TEST001")

    # 添加测试记录
    base_value = 5.5
    for i in range(10):
        value = base_value + i * 0.3
        result_set.add_record(
            type("TestRecord", (), {
                "patient_id": "TEST001",
                "test_code": "GLU",
                "test_name": "空腹血糖",
                "result_value": value,
                "unit": "mmol/L",
                "reference_range": "3.9-6.1",
                "is_abnormal": value > 6.1,
                "sample_time": datetime(2024, 1, 1) + timedelta(days=i),
                "report_time": datetime(2024, 1, 1) + timedelta(days=i, hours=2),
                "order_index": i
            })()
        )

    # 检测矛盾
    engine = ContradictionEngine()
    contradictions = engine.detect_all(result_set)

    # 分析趋势
    analyzer = TrendAnalyzer()
    trend_summaries = analyzer.analyze_all(result_set)

    # 生成报告
    generator = ReportGenerator()
    html_content = generator.generate_html_report(
        result_set=result_set,
        contradictions=contradictions,
        trend_summaries=trend_summaries,
    )

    print(f"生成的报告长度: {len(html_content)} 字符")
    print("报告生成成功！")