"""
批量处理工具 - 支持多患者批量处理，生成合并报告
"""
import os
import sys
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict

# 添加 src 目录到 path（与其他模块保持一致）
sys.path.insert(0, str(Path(__file__).parent))

from data_models import TestResultSet
from data_importer import CSVImporter
from contradiction_engine import ContradictionEngine
from trend_analyzer import TrendAnalyzer
from narrative_generator import NarrativeGenerator
from contradiction_aggregator import ContradictionAggregator


@dataclass
class BatchResult:
    """批量处理单条结果"""
    patient_id: str
    success: bool
    contradiction_count: int = 0
    trend_summary: Optional[Dict] = None
    error_message: str = ""
    processing_time_ms: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'patient_id': self.patient_id,
            'success': self.success,
            'contradiction_count': self.contradiction_count,
            'trend_summary': self.trend_summary,
            'error_message': self.error_message,
            'processing_time_ms': self.processing_time_ms,
        }


@dataclass
class BatchSummary:
    """批量处理汇总"""
    total_count: int
    success_count: int
    failure_count: int
    total_contradictions: int
    contradiction_by_type: Dict[str, int]
    top_contradiction_tests: List[tuple]
    processing_time_seconds: float
    output_directory: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            'total_count': self.total_count,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'total_contradictions': self.total_contradictions,
            'contradiction_by_type': self.contradiction_by_type,
            'top_contradiction_tests': self.top_contradiction_tests,
            'processing_time_seconds': self.processing_time_seconds,
            'output_directory': self.output_directory,
        }


class BatchProcessor:
    """批量处理器"""

    def __init__(
        self,
        max_workers: int = 4,
        output_dir: str = "data/batch_reports",
        contradiction_config: Optional[Dict] = None
    ):
        """
        Args:
            max_workers: 最大并发数
            output_dir: 输出目录
            contradiction_config: 矛盾检测配置
        """
        self.max_workers = max_workers
        self.output_dir = Path(output_dir)
        self.contradiction_config = contradiction_config or {}

        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 初始化组件
        self.importer = CSVImporter()
        self.contradiction_engine = ContradictionEngine(contradiction_config)
        self.trend_analyzer = TrendAnalyzer()
        # NarrativeGenerator 会自动检测 API key，不存在时自动进入 mock 模式
        self.narrative_generator = NarrativeGenerator()
        # aggregator 需要在有矛盾数据时单独创建

    def process_single(self, csv_path: str) -> BatchResult:
        """处理单个患者的CSV文件"""
        import time
        start_time = time.time()

        try:
            # 解析患者ID（从文件名或CSV内容）
            patient_id = Path(csv_path).stem.replace('sample_', '').replace('patient_', '')

            # 导入数据
            result_set = self.importer.import_file(csv_path)
            if result_set.record_count == 0:
                return BatchResult(
                    patient_id=patient_id,
                    success=False,
                    error_message="CSV文件中无有效记录"
                )

            # 检测矛盾
            contradictions = self.contradiction_engine.detect_all(result_set)

            # 趋势分析
            trends = {}
            for test_code in result_set.test_codes:
                trend = self.trend_analyzer.analyze(result_set, test_code)
                if trend:
                    trends[test_code] = trend.to_dict() if hasattr(trend, 'to_dict') else trend

            processing_time = int((time.time() - start_time) * 1000)

            return BatchResult(
                patient_id=result_set.patient_id,
                success=True,
                contradiction_count=len(contradictions),
                trend_summary=trends,
                processing_time_ms=processing_time
            )

        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            return BatchResult(
                patient_id=patient_id or "unknown",
                success=False,
                error_message=str(e),
                processing_time_ms=processing_time
            )

    def process_directory(self, input_dir: str, pattern: str = "*.csv") -> List[BatchResult]:
        """
        处理目录下所有CSV文件

        Args:
            input_dir: 输入目录
            pattern: 文件匹配模式

        Returns:
            处理结果列表
        """
        input_path = Path(input_dir)
        csv_files = list(input_path.glob(pattern))

        if not csv_files:
            return []

        results = []

        # 使用线程池并发处理
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_file = {
                executor.submit(self.process_single, str(csv_file)): csv_file
                for csv_file in csv_files
            }

            for future in as_completed(future_to_file):
                csv_file = future_to_file[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    results.append(BatchResult(
                        patient_id=csv_file.stem,
                        success=False,
                        error_message=str(e)
                    ))

        return results

    def generate_batch_summary(
        self,
        results: List[BatchResult],
        output_path: Optional[str] = None
    ) -> BatchSummary:
        """
        生成批量处理汇总

        Args:
            results: 处理结果列表
            output_path: 汇总JSON输出路径

        Returns:
            批量处理汇总
        """
        if not results:
            return BatchSummary(
                total_count=0,
                success_count=0,
                failure_count=0,
                total_contradictions=0,
                contradiction_by_type={},
                top_contradiction_tests=[],
                processing_time_seconds=0.0,
                output_directory=str(self.output_dir)
            )

        total_time = sum(r.processing_time_ms for r in results) / 1000
        success_results = [r for r in results if r.success]
        failure_results = [r for r in results if not r.success]

        total_contradictions = sum(r.contradiction_count for r in success_results)

        # 按检验项目统计矛盾
        test_contradiction_count: Dict[str, int] = {}
        for r in success_results:
            if r.trend_summary:
                for test_code in r.trend_summary.keys():
                    # 这里简化处理，实际应从矛盾引擎获取更详细的统计
                    test_contradiction_count[test_code] = test_contradiction_count.get(test_code, 0)

        # TOP 矛盾检验项目
        top_tests = sorted(
            test_contradiction_count.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]

        summary = BatchSummary(
            total_count=len(results),
            success_count=len(success_results),
            failure_count=len(failure_results),
            total_contradictions=total_contradictions,
            contradiction_by_type={},  # 可通过 aggregator 扩展
            top_contradiction_tests=top_tests,
            processing_time_seconds=total_time,
            output_directory=str(self.output_dir)
        )

        # 保存汇总到文件
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(summary.to_dict(), f, ensure_ascii=False, indent=2)

        return summary


def main():
    """测试批量处理"""
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

    console = Console()

    # 创建批量处理器
    processor = BatchProcessor(
        max_workers=4,
        output_dir="data/batch_reports",
        use_mock_llm=True
    )

    # 检查示例数据目录
    sample_dir = Path("data/sample_batch")
    if not sample_dir.exists():
        console.print("[yellow]示例数据目录不存在，正在创建...[/yellow]")
        sample_dir.mkdir(parents=True, exist_ok=True)

        # 创建示例文件
        import csv
        from datetime import datetime, timedelta

        for patient_id in ['P001', 'P002', 'P003']:
            sample_file = sample_dir / f"patient_{patient_id}.csv"
            with open(sample_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'PatientID', 'TestCode', 'TestName', 'ResultValue', 'Unit',
                    'ReferenceRange', 'IsAbnormal', 'SampleTime', 'ReportTime', 'OrderIndex'
                ])

                base_time = datetime(2024, 1, 1, 8, 0)
                for i in range(5):
                    writer.writerow([
                        patient_id,
                        'GLU',
                        '血糖',
                        round(5.0 + (i * 0.5) + (1 if i == 2 else 0), 1),  # 第3次稍高
                        'mmol/L',
                        '3.9-6.1',
                        'FALSE' if i != 2 else 'TRUE',
                        (base_time + timedelta(days=i)).strftime('%Y-%m-%d %H:%M:%S'),
                        (base_time + timedelta(days=i, hours=2)).strftime('%Y-%m-%d %H:%M:%S'),
                        i + 1
                    ])

    # 执行批量处理
    console.print("\n[bold blue]开始批量处理...[/bold blue]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]处理患者数据...", total=None)

        results = processor.process_directory(str(sample_dir))
        progress.update(task, completed=True)

    # 显示结果
    console.print(f"\n[green]批量处理完成！共处理 {len(results)} 个文件[/green]")

    for result in results:
        if result.success:
            console.print(
                f"  [green]✓[/green] {result.patient_id}: "
                f"{result.contradiction_count} 个矛盾点 ({result.processing_time_ms}ms)"
            )
        else:
            console.print(
                f"  [red]✗[/red] {result.patient_id}: {result.error_message}"
            )

    # 生成汇总
    summary = processor.generate_batch_summary(
        results,
        output_path=str(processor.output_dir / "batch_summary.json")
    )

    console.print(f"\n[bold]汇总统计：[/bold]")
    console.print(f"  总数: {summary.total_count}")
    console.print(f"  成功: {summary.success_count}")
    console.print(f"  失败: {summary.failure_count}")
    console.print(f"  总矛盾点: {summary.total_contradictions}")
    console.print(f"  处理时间: {summary.processing_time_seconds:.2f}s")
    console.print(f"  输出目录: {summary.output_directory}")


if __name__ == '__main__':
    main()