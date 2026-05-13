"""
矛盾检测阈值配置模块 - 支持 YAML 配置和 CLI 配置向导
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass, asdict, fields
import yaml

from rich.console import Console
from rich.prompt import Prompt, Confirm, FloatPrompt, IntPrompt
from rich.table import Table
from rich.syntax import Syntax

from .config import get_config, ContradictionThresholds, TrendThresholds


console = Console()


@dataclass
class ThresholdConfig:
    """阈值配置类，支持 YAML 序列化"""

    # 数值矛盾阈值
    change_threshold_pct: float = 0.5  # 变化率阈值（50%）
    time_window_hours: int = 24  # 时间窗口（小时）

    # 参考范围违背阈值
    deviation_threshold: float = 2.0  # 偏离倍数

    # 时间矛盾阈值
    max_advance_minutes: int = 0  # 报告时间早于采样时间的最大容许分钟数
    max_delay_hours: int = 48  # 采样到报告的最大容许小时数

    # 趋势分析阈值
    std_dev_threshold: float = 2.0  # 拐点检测标准差倍数
    slope_threshold: float = 0.01  # 斜率阈值

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ThresholdConfig':
        """从字典创建"""
        return cls(**{k: v for k, v in data.items() if k in [f.name for f in fields(cls)]})

    def to_yaml(self) -> str:
        """导出为 YAML 格式"""
        data = {
            'contradiction': {
                'change_threshold_pct': self.change_threshold_pct,
                'time_window_hours': self.time_window_hours,
                'deviation_threshold': self.deviation_threshold,
                'max_advance_minutes': self.max_advance_minutes,
                'max_delay_hours': self.max_delay_hours,
            },
            'trend': {
                'std_dev_threshold': self.std_dev_threshold,
                'slope_threshold': self.slope_threshold,
            }
        }
        return yaml.dump(data, allow_unicode=True, sort_keys=False)

    @classmethod
    def from_yaml(cls, yaml_str: str) -> 'ThresholdConfig':
        """从 YAML 字符串加载"""
        data = yaml.safe_load(yaml_str)
        return cls.from_dict({
            **data.get('contradiction', {}),
            **data.get('trend', {}),
        })


def load_threshold_config(config_path: Optional[str] = None) -> ThresholdConfig:
    """从 YAML 文件加载阈值配置"""
    if config_path is None:
        # 查找默认位置
        possible_paths = [
            Path.cwd() / "config.yaml",
            Path(__file__).parent.parent / "config.yaml",
        ]
        for path in possible_paths:
            if path.exists():
                config_path = str(path)
                break

    if config_path and Path(config_path).exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
            return _parse_yaml_config(data)

    # 返回默认配置
    return _get_default_threshold_config()


def _parse_yaml_config(data: Dict[str, Any]) -> ThresholdConfig:
    """解析 YAML 配置数据"""
    contradiction = data.get('contradiction', {})
    trend = data.get('trend', {})

    return ThresholdConfig(
        change_threshold_pct=contradiction.get('change_threshold_pct', 0.5),
        time_window_hours=contradiction.get('time_window_hours', 24),
        deviation_threshold=contradiction.get('deviation_threshold', 2.0),
        max_advance_minutes=contradiction.get('max_advance_minutes', 0),
        max_delay_hours=contradiction.get('max_delay_hours', 48),
        std_dev_threshold=trend.get('std_dev_threshold', 2.0),
        slope_threshold=trend.get('slope_threshold', 0.01),
    )


def _get_default_threshold_config() -> ThresholdConfig:
    """获取默认阈值配置"""
    return ThresholdConfig()


def _get_current_thresholds() -> ThresholdConfig:
    """从全局配置获取当前阈值"""
    config = get_config()
    return ThresholdConfig(
        change_threshold_pct=config.contradiction_thresholds.change_threshold_pct,
        time_window_hours=config.contradiction_thresholds.time_window_hours,
        deviation_threshold=config.contradiction_thresholds.deviation_threshold,
        max_advance_minutes=config.contradiction_thresholds.max_advance_minutes,
        max_delay_hours=config.contradiction_thresholds.max_delay_hours,
        std_dev_threshold=config.trend_thresholds.std_dev_threshold,
        slope_threshold=config.trend_thresholds.slope_threshold,
    )


def save_threshold_config(config: ThresholdConfig, output_path: str = "config.yaml") -> bool:
    """保存阈值配置到 YAML 文件"""
    try:
        # 读取现有配置（如果存在）
        existing_data = {}
        if Path(output_path).exists():
            with open(output_path, 'r', encoding='utf-8') as f:
                existing_data = yaml.safe_load(f) or {}

        # 合并配置
        existing_data.setdefault('contradiction', {})
        existing_data.setdefault('trend', {})

        # 更新矛盾检测配置
        existing_data['contradiction']['change_threshold_pct'] = config.change_threshold_pct
        existing_data['contradiction']['time_window_hours'] = config.time_window_hours
        existing_data['contradiction']['deviation_threshold'] = config.deviation_threshold
        existing_data['contradiction']['max_advance_minutes'] = config.max_advance_minutes
        existing_data['contradiction']['max_delay_hours'] = config.max_delay_hours

        # 更新趋势分析配置
        existing_data['trend']['std_dev_threshold'] = config.std_dev_threshold
        existing_data['trend']['slope_threshold'] = config.slope_threshold

        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(existing_data, f, allow_unicode=True, sort_keys=False)

        return True
    except Exception as e:
        console.print(f"[red]保存配置失败: {e}[/red]")
        return False


def run_config_wizard() -> Optional[ThresholdConfig]:
    """运行 CLI 配置向导"""
    console.print("\n[bold cyan]=== 矛盾检测阈值配置向导 ===[/bold cyan]\n")

    # 获取当前配置
    current = _get_current_thresholds()

    console.print("[dim]按 Enter 使用默认值（显示在方括号中）[/dim]\n")

    # 数值矛盾阈值
    console.print("[bold]数值矛盾检测[/bold]")
    change_threshold = FloatPrompt.ask(
        "变化率阈值（%）",
        default=current.change_threshold_pct * 100,
        console=console
    ) / 100

    time_window = IntPrompt.ask(
        "时间窗口（小时）",
        default=current.time_window_hours,
        console=console
    )

    # 参考范围违背阈值
    console.print("\n[bold]参考范围违背检测[/bold]")
    deviation = FloatPrompt.ask(
        "偏离倍数（超过参考范围的多少倍判定为异常）",
        default=current.deviation_threshold,
        console=console
    )

    # 时间矛盾阈值
    console.print("\n[bold]时间矛盾检测[/bold]")
    max_advance = IntPrompt.ask(
        "报告时间早于采样时间的最大容许分钟数",
        default=current.max_advance_minutes,
        console=console
    )

    max_delay = IntPrompt.ask(
        "采样到报告的最大容许小时数",
        default=current.max_delay_hours,
        console=console
    )

    # 趋势分析阈值
    console.print("\n[bold]趋势分析[/bold]")
    std_dev = FloatPrompt.ask(
        "拐点检测标准差倍数",
        default=current.std_dev_threshold,
        console=console
    )

    slope = FloatPrompt.ask(
        "斜率阈值（变化率低于此值视为平稳）",
        default=current.slope_threshold,
        console=console
    )

    # 创建新配置
    new_config = ThresholdConfig(
        change_threshold_pct=change_threshold,
        time_window_hours=time_window,
        deviation_threshold=deviation,
        max_advance_minutes=max_advance,
        max_delay_hours=max_delay,
        std_dev_threshold=std_dev,
        slope_threshold=slope,
    )

    # 显示配置摘要
    console.print("\n[bold cyan]配置摘要[/bold cyan]")
    table = Table(show_header=True)
    table.add_column("配置项")
    table.add_column("值")

    table.add_row("变化率阈值", f"{new_config.change_threshold_pct * 100:.1f}%")
    table.add_row("时间窗口", f"{new_config.time_window_hours} 小时")
    table.add_row("偏离倍数", f"{new_config.deviation_threshold}x")
    table.add_row("最大提前分钟数", f"{new_config.max_advance_minutes} 分钟")
    table.add_row("最大延迟小时数", f"{new_config.max_delay_hours} 小时")
    table.add_row("标准差倍数", f"{new_config.std_dev_threshold}")
    table.add_row("斜率阈值", f"{new_config.slope_threshold}")

    console.print(table)

    # 确认保存
    if Confirm.ask("\n保存此配置？", default=True, console=console):
        return new_config
    else:
        console.print("[yellow]配置已取消[/yellow]")
        return None


def display_current_config() -> None:
    """显示当前配置"""
    config = _get_current_thresholds()

    table = Table(title="当前阈值配置", show_header=True)
    table.add_column("配置项", style="cyan")
    table.add_column("值", style="green")
    table.add_column("说明", style="dim")

    table.add_row(
        "变化率阈值",
        f"{config.change_threshold_pct * 100:.1f}%",
        "数值变化超过此比例判定为矛盾"
    )
    table.add_row(
        "时间窗口",
        f"{config.time_window_hours} 小时",
        "在此时间窗口内检测矛盾"
    )
    table.add_row(
        "偏离倍数",
        f"{config.deviation_threshold}x",
        "超过参考范围此倍数判定为异常"
    )
    table.add_row(
        "最大提前分钟数",
        f"{config.max_advance_minutes} 分钟",
        "报告时间早于采样时间的容许值"
    )
    table.add_row(
        "最大延迟小时数",
        f"{config.max_delay_hours} 小时",
        "采样到报告的最大容许时间"
    )
    table.add_row(
        "标准差倍数",
        f"{config.std_dev_threshold}",
        "超过此倍数标准差判定为拐点"
    )
    table.add_row(
        "斜率阈值",
        f"{config.slope_threshold}",
        "变化率低于此值视为平稳"
    )

    console.print(table)


def apply_config_to_global(config: ThresholdConfig) -> None:
    """将配置应用到全局配置"""
    global_config = get_config()

    global_config.contradiction_thresholds = ContradictionThresholds(
        change_threshold_pct=config.change_threshold_pct,
        time_window_hours=config.time_window_hours,
        deviation_threshold=config.deviation_threshold,
        max_advance_minutes=config.max_advance_minutes,
        max_delay_hours=config.max_delay_hours,
    )

    global_config.trend_thresholds = TrendThresholds(
        std_dev_threshold=config.std_dev_threshold,
        slope_threshold=config.slope_threshold,
    )


def export_config_yaml(config: ThresholdConfig, output_path: str = "config.yaml") -> bool:
    """导出配置到 YAML 文件"""
    return save_threshold_config(config, output_path)


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == 'show':
            display_current_config()

        elif command == 'wizard':
            new_config = run_config_wizard()
            if new_config:
                if save_threshold_config(new_config):
                    console.print("[green]配置已保存到 config.yaml[/green]")
                    apply_config_to_global(new_config)
                else:
                    console.print("[red]配置保存失败[/red]")

        elif command == 'export':
            config = _get_current_thresholds()
            output = sys.argv[2] if len(sys.argv) > 2 else "thresholds.yaml"
            if export_config_yaml(config, output):
                console.print(f"[green]配置已导出到 {output}[/green]")
            else:
                console.print("[red]导出失败[/red]")

        elif command == 'load':
            path = sys.argv[2] if len(sys.argv) > 2 else "config.yaml"
            config = load_threshold_config(path)
            if config:
                display_current_config()
                apply_config_to_global(config)
                console.print("[green]配置已加载[/green]")

        else:
            console.print(f"[red]未知命令: {command}[/red]")
            console.print("可用命令: show, wizard, export, load")

    else:
        # 默认显示当前配置
        display_current_config()
        console.print("\n[dim]使用 --help 查看更多命令[/dim]")