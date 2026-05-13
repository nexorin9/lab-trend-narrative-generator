"""
CLI 主工具 - Rich CLI 主入口，支持交互式患者ID查询和批量CSV处理
"""
import os
import sys
import json
import argparse
from datetime import datetime
from typing import Optional, List
from pathlib import Path

# 添加 src 目录到 path
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich import print as rprint

from data_models import TestResultSet
from data_importer import CSVImporter
from contradiction_engine import ContradictionEngine
from trend_analyzer import TrendAnalyzer
from narrative_generator import NarrativeGenerator
from report_generator import ReportGenerator
from cache import get_cache, clear_all_caches, get_cache_stats
from exceptions import (
    DataImportError,
    ContradictionDetectionError,
    TrendAnalysisError,
    NarrativeGenerationError,
    ReportGenerationError,
    handle_exception,
    format_exception,
)


console = Console()


def setup_argparse() -> argparse.ArgumentParser:
    """设置命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description='检验报告矛盾追踪与趋势叙事生成器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 单患者查询
  python cli.py --patient-id P001

  # 批量处理 CSV
  python cli.py --csv data/sample_test_records.csv

  # 输出 HTML 报告
  python cli.py --patient-id P001 --output report.html --format html

  # 使用模拟数据模式
  python cli.py --patient-id P001 --mock
        """
    )

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--patient-id', '-p', type=str, help='患者ID')
    input_group.add_argument('--csv', '-c', type=str, help='CSV 文件路径（批量处理）')

    parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    parser.add_argument('--format', '-f', choices=['cli', 'json', 'html', 'pdf', 'excel'], default='cli',
                        help='输出格式（默认: cli）')
    parser.add_argument('--mock', action='store_true', help='使用模拟数据模式')
    parser.add_argument('--api-key', type=str, help='API 密钥（也可通过环境变量 OPENAI_API_KEY 或 ANTHROPIC_API_KEY 设置）')
    parser.add_argument('--no-trend', action='store_true', help='跳过趋势分析')
    parser.add_argument('--no-narrative', action='store_true', help='跳过叙事生成')

    return parser


def load_sample_data(patient_id: str) -> TestResultSet:
    """加载示例数据（用于 mock 模式）"""
    # 创建模拟数据
    result_set = TestResultSet(patient_id=patient_id)

    base_time = datetime(2024, 1, 1, 8, 0)

    # 血糖记录（带矛盾）
    records_data = [
        {'code': 'GLU', 'name': '血糖', 'value': 5.5, 'abnormal': False, 'ref': '3.9-6.1'},
        {'code': 'GLU', 'name': '血糖', 'value': 12.5, 'abnormal': True, 'ref': '3.9-6.1'},
        {'code': 'GLU', 'name': '血糖', 'value': 2.8, 'abnormal': True, 'ref': '3.9-6.1'},  # 矛盾
        {'code': 'GLU', 'name': '血糖', 'value': 6.5, 'abnormal': True, 'ref': '3.9-6.1'},
        {'code': 'GLU', 'name': '血糖', 'value': 7.8, 'abnormal': True, 'ref': '3.9-6.1'},
    ]

    for i, data in enumerate(records_data):
        from data_models import TestRecord
        result_set.add_record(TestRecord(
            patient_id=patient_id,
            test_code=data['code'],
            test_name=data['name'],
            result_value=data['value'],
            unit='mmol/L',
            reference_range=data['ref'],
            is_abnormal=data['abnormal'],
            sample_time=base_time,
            report_time=base_time,
            order_index=i
        ))
        base_time = base_time

    return result_set


def analyze_patient(
    patient_id: str,
    data: Optional[TestResultSet] = None,
    mock: bool = False,
    api_key: Optional[str] = None,
    enable_trend: bool = True,
    enable_narrative: bool = True,
    use_cache: bool = True
) -> dict:
    """
    分析患者检验数据

    Returns:
        dict: 包含矛盾、趋势、叙事的结果
    """
    cache = get_cache() if use_cache else None

    # 使用模拟数据或从 CSV 加载
    if data is None:
        if mock:
            console.print("[yellow]使用模拟数据模式[/yellow]")
            data = load_sample_data(patient_id)
        else:
            console.print("[red]错误: 需要提供数据或启用 --mock 模式[/red]")
            return {}

    # 缓存患者记录
    if cache:
        cache.cache_patient_records(patient_id, data)

    # 矛盾检测（尝试从缓存获取）
    if cache:
        cached_result = cache.get_contradiction_result(patient_id)
        if cached_result is not None:
            console.print("[dim]从缓存获取矛盾检测结果[/dim]")
            # 缓存命中，但趋势和叙事可能需要重新生成
            contradictions = [Contradiction.from_dict(c) for c in cached_result.get('contradictions', [])]
        else:
            engine = ContradictionEngine()
            contradictions = engine.detect_all(data)
            # 缓存矛盾检测结果
            cache.cache_contradiction_result(
                patient_id,
                {'contradictions': [c.to_dict() for c in contradictions]}
            )
    else:
        engine = ContradictionEngine()
        contradictions = engine.detect_all(data)

    # 趋势分析
    trends = []
    if enable_trend:
        analyzer = TrendAnalyzer()
        trends = analyzer.analyze_all(data)

    # 叙事生成
    narratives = {}
    if enable_narrative:
        generator = NarrativeGenerator(api_key=api_key)

        if contradictions:
            narratives['contradiction'] = generator.generate_contradiction_narrative(contradictions)

        for trend in trends:
            narratives[f'trend_{trend.test_code}'] = generator.generate_trend_narrative(trend)

        narratives['patient_summary'] = generator.generate_patient_summary(
            patient_id, data.record_count, data.test_codes, contradictions, trends
        )

    return {
        'patient_id': patient_id,
        'contradictions': contradictions,
        'trends': trends,
        'narratives': narratives,
        'data': data,
    }


def display_cli_output(result: dict):
    """在 CLI 中显示结果"""
    patient_id = result['patient_id']
    data = result['data']

    console.print(Panel(f"[bold cyan]患者 {patient_id} 检验报告分析[/bold cyan]"))
    console.print(f"检验记录数: {data.record_count}")
    console.print(f"检验项目数: {len(data.test_codes)}")
    console.print()

    # 矛盾点
    contradictions = result['contradictions']
    if contradictions:
        console.print(f"[bold red]检测到 {len(contradictions)} 个矛盾点:[/bold red]")

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("类型", style="cyan")
        table.add_column("检验项目", style="green")
        table.add_column("严重性", style="yellow")
        table.add_column("描述", style="white")

        for c in contradictions:
            table.add_row(
                c.contradiction_type.value,
                c.test_name,
                c.severity.value,
                c.description[:50] + "..." if len(c.description) > 50 else c.description
            )

        console.print(table)
        console.print()

        # 叙事
        if 'contradiction' in result['narratives']:
            narrative = result['narratives']['contradiction']
            console.print(Panel(narrative.content, title="矛盾叙事", border_style="red"))
            console.print()
    else:
        console.print("[green]未检测到明显矛盾点[/green]")
        console.print()

    # 趋势
    trends = result['trends']
    if trends:
        console.print(f"[bold cyan]趋势分析:[/bold cyan]")

        trend_table = Table(show_header=True, header_style="bold blue")
        trend_table.add_column("检验项目", style="green")
        trend_table.add_column("趋势", style="cyan")
        trend_table.add_column("变化率", style="yellow")
        trend_table.add_column("描述", style="white")

        for trend in trends:
            trend_table.add_row(
                trend.test_name,
                trend.direction.value,
                f"{trend.change_rate:.1f}%",
                trend.description[:40] + "..." if len(trend.description) > 40 else trend.description
            )

        console.print(trend_table)
        console.print()

    # 患者摘要叙事
    if 'patient_summary' in result['narratives']:
        summary = result['narratives']['patient_summary']
        console.print(Panel(summary.content, title="患者摘要", border_style="cyan"))


def save_json_output(result: dict, output_path: str):
    """保存 JSON 格式结果"""
    output = {
        'patient_id': result['patient_id'],
        'record_count': result['data'].record_count,
        'test_codes': result['data'].test_codes,
        'contradictions': [c.to_dict() for c in result['contradictions']],
        'trends': [t.to_dict() for t in result['trends']],
        'narratives': {k: v.to_dict() if hasattr(v, 'to_dict') else str(v)
                       for k, v in result['narratives'].items()},
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    console.print(f"[green]结果已保存到 {output_path}[/green]")


def batch_process_csv(csv_path: str, mock: bool = False, api_key: Optional[str] = None):
    """批量处理 CSV 文件"""
    console.print(f"[bold]批量处理 CSV: {csv_path}[/bold]")

    importer = CSVImporter()
    try:
        result_sets = importer.import_files([csv_path])
    except DataImportError as e:
        console.print(f"[red]数据导入错误: {e}[/red]")
        return
    except Exception as e:
        error_info = handle_exception(e)
        console.print(f"[red]导入失败: {error_info['message']}[/red]")
        return

    for result_set in result_sets:
        console.print(f"\n[cyan]处理患者: {result_set.patient_id}[/cyan]")
        result = analyze_patient(result_set.patient_id, result_set, mock, api_key)

        # 显示简要结果
        console.print(f"  矛盾点: {len(result['contradictions'])}")
        console.print(f"  趋势分析: {len(result['trends'])} 项")


def interactive_mode(api_key: Optional[str] = None):
    """交互式查询模式，支持多轮对话式查询"""
    try:
        import readline
        # 启用命令补全
        readline.set_completer(_complete_patient_id)
        readline.parse_and_bind('tab: complete')
        readline.parse_and_bind('set show-all-if-ambiguous on')
    except ImportError:
        pass  # readline 不可用时降级

    console.print("[bold cyan]检验报告矛盾追踪 - 交互式模式[/bold cyan]")
    console.print("输入患者ID进行查询，输入 'help' 查看命令，输入 'quit' 退出\n")
    console.print("[dim]快捷键: Tab 补全, Ctrl+C 退出[/dim]\n")

    history = []  # 命令历史

    while True:
        try:
            patient_id = console.input("[bold green]患者ID > [/bold green]").strip()

            if patient_id.lower() in ['quit', 'exit', 'q']:
                console.print("[yellow]退出交互式模式[/yellow]")
                break

            if patient_id.lower() == 'help':
                _show_help()
                continue

            if patient_id.lower() == 'history':
                _show_history(history)
                continue

            if patient_id.lower() == 'clear':
                console.clear()
                console.print("[bold cyan]检验报告矛盾追踪 - 交互式模式[/bold cyan]\n")
                continue

            if not patient_id:
                continue

            # 记录历史
            if patient_id not in history:
                history.append(patient_id)

            console.print()

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("分析中...", total=None)

                result = analyze_patient(patient_id, mock=True, api_key=api_key)

            console.print()
            display_cli_output(result)
            console.print()

        except KeyboardInterrupt:
            console.print("\n[yellow]退出交互式模式[/yellow]")
            break
        except Exception as e:
            console.print(f"[red]错误: {e}[/red]")


def _complete_patient_id(text: str, state: int) -> Optional[str]:
    """命令补全回调"""
    sample_ids = ['P001', 'P002', 'P003', 'P004', 'P005']
    commands = ['help', 'quit', 'exit', 'history', 'clear']

    if not text:
        candidates = sample_ids + commands
    else:
        candidates = [sid for sid in sample_ids if sid.startswith(text.upper())] + \
                      [cmd for cmd in commands if cmd.startswith(text.lower())]

    try:
        return candidates[state]
    except IndexError:
        return None


def _show_help():
    """显示帮助信息"""
    help_text = """
[bold cyan]可用命令:[/bold cyan]

  [green]患者ID[/green]     输入患者ID查询检验矛盾（如 P001）
  [green]help[/green]       显示此帮助信息
  [green]history[/green]     显示查询历史
  [green]clear[/green]       清屏
  [green]quit/exit/q[/green] 退出交互式模式

[dim]快捷键: Tab 补全命令[/dim]
"""
    console.print(Panel(help_text, title="帮助", border_style="cyan"))


def _show_history(history: List[str]):
    """显示查询历史"""
    if not history:
        console.print("[yellow]暂无查询历史[/yellow]")
        return

    console.print("[bold cyan]查询历史:[/bold cyan]")
    for i, patient_id in enumerate(history, 1):
        console.print(f"  {i}. {patient_id}")


def main():
    parser = setup_argparse()
    args = parser.parse_args()

    # 交互式模式
    if args.patient_id == '-' and not sys.stdin.isatty():
        # 从 stdin 读取患者ID
        patient_id = sys.stdin.read().strip()
        args.patient_id = patient_id

    # 批量处理模式
    if args.csv:
        batch_process_csv(args.csv, args.mock, args.api_key)
        return

    # 单患者查询
    if args.patient_id:
        # 如果是 '-'，进入交互式模式
        if args.patient_id == '-':
            interactive_mode(args.api_key)
            return

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("分析中...", total=None)

            result = analyze_patient(
                args.patient_id,
                mock=args.mock,
                api_key=args.api_key,
                enable_trend=not args.no_trend,
                enable_narrative=not args.no_narrative
            )

        # 输出结果
        if args.format == 'cli':
            display_cli_output(result)
        elif args.format == 'json':
            if args.output:
                save_json_output(result, args.output)
            else:
                console.print(json.dumps({
                    'patient_id': result['patient_id'],
                    'contradictions': [c.to_dict() for c in result['contradictions']],
                    'trends': [t.to_dict() for t in result['trends']],
                }, ensure_ascii=False, indent=2))
        elif args.format in ('html', 'pdf', 'excel'):
            if not args.output:
                console.print(f"[red]错误: --format {args.format} 需要指定 --output 文件路径[/red]")
                return

            report_gen = ReportGenerator()
            try:
                if args.format == 'html':
                    html_content = report_gen.generate_html_report(
                        result_set=result['data'],
                        contradictions=result['contradictions'],
                        trend_summaries=result['trends'],
                        narrative=result['narratives'].get('contradiction', {}).content if result['narratives'] else None,
                        trend_narrative=result['narratives'].get('patient_summary', {}).content if result['narratives'] else None,
                        output_path=args.output,
                    )
                    console.print(f"[green]HTML 报告已保存到 {args.output}[/green]")
                elif args.format == 'pdf':
                    pdf_path = report_gen.export_pdf(
                        result_set=result['data'],
                        contradictions=result['contradictions'],
                        trend_summaries=result['trends'],
                        narrative=result['narratives'].get('contradiction', {}).content if result['narratives'] else None,
                        trend_narrative=result['narratives'].get('patient_summary', {}).content if result['narratives'] else None,
                        output_path=args.output,
                    )
                    console.print(f"[green]PDF 报告已保存到 {pdf_path}[/green]")
                elif args.format == 'excel':
                    excel_path = report_gen.export_excel(
                        result_set=result['data'],
                        contradictions=result['contradictions'],
                        trend_summaries=result['trends'],
                        output_path=args.output,
                    )
                    console.print(f"[green]Excel 报告已保存到 {excel_path}[/green]")
            except ImportError as e:
                console.print(f"[red]缺少依赖: {e}[/red]")
                console.print("[yellow]请安装相应依赖后重试: pip install weasyprint openpyxl[/yellow]")
            except Exception as e:
                console.print(f"[red]生成报告失败: {e}[/red]")


if __name__ == '__main__':
    main()