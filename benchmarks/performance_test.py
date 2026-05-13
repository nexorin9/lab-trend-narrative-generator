"""
性能基准测试 - 测试大数据量处理性能
测试数据导入、矛盾检测、报告生成各阶段耗时
"""
import sys
import time
import json
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from data_importer import CSVImporter
from contradiction_engine import ContradictionEngine
from trend_analyzer import TrendAnalyzer
from report_generator import ReportGenerator


def benchmark_data_import(csv_path: str) -> dict:
    """测试数据导入性能"""
    print(f"\n{'='*60}")
    print(f"测试阶段: 数据导入")
    print(f"{'='*60}")

    importer = CSVImporter()

    start_time = time.perf_counter()
    result_set = importer.import_file(csv_path)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    record_count = result_set.record_count

    print(f"导入记录数: {record_count}")
    print(f"耗时: {elapsed:.3f} 秒")
    print(f"速度: {record_count / elapsed:.0f} 条/秒")

    return {
        'stage': 'data_import',
        'elapsed_seconds': round(elapsed, 3),
        'record_count': record_count,
        'records_per_second': round(record_count / elapsed, 0) if elapsed > 0 else 0
    }


def benchmark_contradiction_detection(result_set) -> dict:
    """测试矛盾检测性能"""
    print(f"\n{'='*60}")
    print(f"测试阶段: 矛盾检测")
    print(f"{'='*60}")

    engine = ContradictionEngine()

    start_time = time.perf_counter()
    contradictions = engine.detect_all(result_set)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    contradiction_count = len(contradictions)
    record_count = result_set.record_count

    print(f"检测记录数: {record_count}")
    print(f"发现矛盾数: {contradiction_count}")
    print(f"耗时: {elapsed:.3f} 秒")
    print(f"速度: {record_count / elapsed:.0f} 条/秒")

    return {
        'stage': 'contradiction_detection',
        'elapsed_seconds': round(elapsed, 3),
        'record_count': record_count,
        'contradiction_count': contradiction_count,
        'records_per_second': round(record_count / elapsed, 0) if elapsed > 0 else 0
    }


def benchmark_trend_analysis(result_set) -> dict:
    """测试趋势分析性能"""
    print(f"\n{'='*60}")
    print(f"测试阶段: 趋势分析")
    print(f"{'='*60}")

    analyzer = TrendAnalyzer()

    start_time = time.perf_counter()
    summaries = analyzer.analyze_all(result_set)
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    test_code_count = len(summaries)
    record_count = result_set.record_count

    print(f"分析记录数: {record_count}")
    print(f"趋势项目数: {test_code_count}")
    print(f"耗时: {elapsed:.3f} 秒")
    print(f"速度: {record_count / elapsed:.0f} 条/秒")

    return {
        'stage': 'trend_analysis',
        'elapsed_seconds': round(elapsed, 3),
        'record_count': record_count,
        'test_code_count': test_code_count,
        'records_per_second': round(record_count / elapsed, 0) if elapsed > 0 else 0
    }


def benchmark_report_generation(result_set, contradictions, trend_summaries) -> dict:
    """测试报告生成性能"""
    print(f"\n{'='*60}")
    print(f"测试阶段: 报告生成")
    print(f"{'='*60}")

    generator = ReportGenerator()

    start_time = time.perf_counter()
    output_path = generator.generate_html_report(
        result_set,
        contradictions,
        trend_summaries,
        output_path=None  # 不实际写入文件
    )
    end_time = time.perf_counter()

    elapsed = end_time - start_time
    record_count = result_set.record_count

    print(f"生成报告记录数: {record_count}")
    print(f"耗时: {elapsed:.3f} 秒")
    print(f"速度: {record_count / elapsed:.0f} 条/秒")

    return {
        'stage': 'report_generation',
        'elapsed_seconds': round(elapsed, 3),
        'record_count': record_count,
        'records_per_second': round(record_count / elapsed, 0) if elapsed > 0 else 0
    }


def run_performance_test(data_path: str = None) -> dict:
    """
    运行完整性能基准测试

    Args:
        data_path: 测试数据路径，默认使用 large_dataset.csv

    Returns:
        dict: 测试结果
    """
    print("\n" + "="*60)
    print("检验报告矛盾追踪与趋势叙事生成器 - 性能基准测试")
    print("="*60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    if data_path is None:
        data_path = Path(__file__).parent.parent / "data" / "large_dataset.csv"

    print(f"数据文件: {data_path}")

    if not Path(data_path).exists():
        print(f"错误: 数据文件不存在: {data_path}")
        print("请先运行 generate_large_dataset.py 生成测试数据")
        return None

    # 阶段1: 数据导入
    result_import = benchmark_data_import(data_path)
    result_set = CSVImporter().import_file(data_path)

    # 阶段2: 矛盾检测
    result_contradiction = benchmark_contradiction_detection(result_set)

    # 阶段3: 趋势分析
    result_trend = benchmark_trend_analysis(result_set)

    # 阶段4: 报告生成
    engine = ContradictionEngine()
    contradictions = engine.detect_all(result_set)
    analyzer = TrendAnalyzer()
    trend_summaries = analyzer.analyze_all(result_set)
    result_report = benchmark_report_generation(result_set, contradictions, trend_summaries)

    # 汇总
    total_elapsed = (
        result_import['elapsed_seconds'] +
        result_contradiction['elapsed_seconds'] +
        result_trend['elapsed_seconds'] +
        result_report['elapsed_seconds']
    )

    print(f"\n{'='*60}")
    print("性能测试汇总")
    print(f"{'='*60}")
    print(f"总耗时: {total_elapsed:.3f} 秒")
    print(f"\n各阶段耗时:")
    print(f"  数据导入:       {result_import['elapsed_seconds']:.3f}s ({result_import['elapsed_seconds']/total_elapsed*100:.1f}%)")
    print(f"  矛盾检测:       {result_contradiction['elapsed_seconds']:.3f}s ({result_contradiction['elapsed_seconds']/total_elapsed*100:.1f}%)")
    print(f"  趋势分析:       {result_trend['elapsed_seconds']:.3f}s ({result_trend['elapsed_seconds']/total_elapsed*100:.1f}%)")
    print(f"  报告生成:       {result_report['elapsed_seconds']:.3f}s ({result_report['elapsed_seconds']/total_elapsed*100:.1f}%)")

    # 找出瓶颈
    stage_times = [
        ('数据导入', result_import['elapsed_seconds']),
        ('矛盾检测', result_contradiction['elapsed_seconds']),
        ('趋势分析', result_trend['elapsed_seconds']),
        ('报告生成', result_report['elapsed_seconds']),
    ]
    bottleneck = max(stage_times, key=lambda x: x[1])
    print(f"\n性能瓶颈: {bottleneck[0]} ({bottleneck[1]:.3f}s)")

    # 构建结果
    results = {
        'test_date': datetime.now().isoformat(),
        'data_file': str(data_path),
        'total_elapsed_seconds': round(total_elapsed, 3),
        'stages': {
            'data_import': result_import,
            'contradiction_detection': result_contradiction,
            'trend_analysis': result_trend,
            'report_generation': result_report,
        },
        'bottleneck': {
            'stage': bottleneck[0],
            'elapsed_seconds': round(bottleneck[1], 3)
        }
    }

    return results


def save_results(results: dict, output_path: str = None):
    """保存测试结果到 JSON 文件"""
    if output_path is None:
        output_path = Path(__file__).parent / "results.json"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n测试结果已保存: {output_path}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='性能基准测试')
    parser.add_argument('--data', '-d', type=str, help='测试数据文件路径')
    parser.add_argument('--output', '-o', type=str, help='结果输出路径')
    args = parser.parse_args()

    # 运行测试
    results = run_performance_test(args.data)

    if results:
        # 保存结果
        save_results(results, args.output)

        # 打印建议
        print(f"\n{'='*60}")
        print("优化建议")
        print(f"{'='*60}")

        bottleneck = results['bottleneck']['stage']
        if bottleneck == '数据导入':
            print("瓶颈在数据导入阶段，可考虑:")
            print("  1. 使用 polars 替代 pandas 加速")
            print("  2. 增加并行读取")
            print("  3. 使用 chunked 读取大文件")
        elif bottleneck == '矛盾检测':
            print("瓶颈在矛盾检测阶段，可考虑:")
            print("  1. 使用 numba/jit 加速计算")
            print("  2. 减少不必要的遍历")
            print("  3. 使用 numpy 向量化操作")
        elif bottleneck == '趋势分析':
            print("瓶颈在趋势分析阶段，可考虑:")
            print("  1. 使用 polars 替代 pandas")
            print("  2. 缓存计算结果")
            print("  3. 减少重复计算")
        elif bottleneck == '报告生成':
            print("瓶颈在报告生成阶段，可考虑:")
            print("  1. 减少 Jinja2 模板渲染开销")
            print("  2. 使用更快的 HTML 生成方式")
            print("  3. 异步写入文件")


if __name__ == '__main__':
    main()