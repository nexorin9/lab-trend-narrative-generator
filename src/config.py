"""
配置管理模块 - 管理项目全局配置
"""
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv


# 全局配置实例
_config_instance: Optional['Config'] = None


@dataclass
class ContradictionThresholds:
    """矛盾检测阈值配置"""
    change_threshold_pct: float = 0.5  # 变化率阈值（50%）
    time_window_hours: int = 24  # 时间窗口（小时）
    deviation_threshold: float = 2.0  # 偏离倍数
    max_advance_minutes: int = 0  # 报告时间早于采样时间的最大容许分钟数
    max_delay_hours: int = 48  # 采样到报告的最大容许小时数


@dataclass
class TrendThresholds:
    """趋势分析阈值配置"""
    std_dev_threshold: float = 2.0  # 拐点检测标准差倍数
    slope_threshold: float = 0.01  # 斜率阈值


class Config:
    """配置管理类（单例模式）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        # 加载 .env 文件
        self._load_env()

        # 配置项
        self.api_key: Optional[str] = None
        self.model: str = "claude-sonnet-4-20250514"
        self.mock_mode: bool = True

        # 阈值配置
        self.contradiction_thresholds = ContradictionThresholds()
        self.trend_thresholds = TrendThresholds()

        # 报告输出路径
        self.output_dir: str = "data/reports"
        self.output_format: str = "html"

        # API 配置
        self.api_host: str = "0.0.0.0"
        self.api_port: int = 8000

        # 日志配置
        self.log_level: str = "INFO"
        self.log_dir: str = "logs"

        # 数据脱敏配置
        self.mask_patient_id: bool = True
        self.mask_name: bool = True
        self.mask_date_of_birth: bool = True

        # 加载配置文件
        self._load_config_file()

    def _load_env(self):
        """从 .env 加载环境变量"""
        # 尝试在多个位置查找 .env 文件
        possible_paths = [
            Path.cwd() / ".env",
            Path(__file__).parent.parent / ".env",
            Path(__file__).parent.parent.parent / ".env",
        ]

        for path in possible_paths:
            if path.exists():
                load_dotenv(path)
                break

        # 读取 API key
        self.api_key = os.environ.get('OPENAI_API_KEY') or os.environ.get('ANTHROPIC_API_KEY')
        self.mock_mode = not bool(self.api_key)

    def _load_config_file(self):
        """从 config.yaml 加载配置"""
        try:
            import yaml

            # 查找 config.yaml
            possible_paths = [
                Path.cwd() / "config.yaml",
                Path(__file__).parent.parent / "config.yaml",
                Path(__file__).parent.parent.parent / "config.yaml",
            ]

            config_path = None
            for path in possible_paths:
                if path.exists():
                    config_path = path
                    break

            if config_path is None:
                return

            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)

            if not config_data:
                return

            # 更新矛盾检测阈值
            if 'contradiction' in config_data:
                c = config_data['contradiction']
                self.contradiction_thresholds.change_threshold_pct = c.get(
                    'change_threshold_pct', self.contradiction_thresholds.change_threshold_pct)
                self.contradiction_thresholds.time_window_hours = c.get(
                    'time_window_hours', self.contradiction_thresholds.time_window_hours)
                self.contradiction_thresholds.deviation_threshold = c.get(
                    'deviation_threshold', self.contradiction_thresholds.deviation_threshold)
                self.contradiction_thresholds.max_advance_minutes = c.get(
                    'max_advance_minutes', self.contradiction_thresholds.max_advance_minutes)
                self.contradiction_thresholds.max_delay_hours = c.get(
                    'max_delay_hours', self.contradiction_thresholds.max_delay_hours)

            # 更新趋势分析阈值
            if 'trend' in config_data:
                t = config_data['trend']
                self.trend_thresholds.std_dev_threshold = t.get(
                    'std_dev_threshold', self.trend_thresholds.std_dev_threshold)
                self.trend_thresholds.slope_threshold = t.get(
                    'slope_threshold', self.trend_thresholds.slope_threshold)

            # 更新输出配置
            if 'output' in config_data:
                o = config_data['output']
                self.output_dir = o.get('output_dir', self.output_dir)
                self.output_format = o.get('format', self.output_format)

            # 更新日志配置
            if 'logging' in config_data:
                l = config_data['logging']
                self.log_level = l.get('level', self.log_level)
                self.log_dir = l.get('dir', self.log_dir)

            # 更新 API 配置
            if 'api' in config_data:
                a = config_data['api']
                self.api_host = a.get('host', self.api_host)
                self.api_port = a.get('port', self.api_port)

            # 更新脱敏配置
            if 'privacy' in config_data:
                p = config_data['privacy']
                self.mask_patient_id = p.get('mask_patient_id', self.mask_patient_id)
                self.mask_name = p.get('mask_name', self.mask_name)
                self.mask_date_of_birth = p.get('mask_date_of_birth', self.mask_date_of_birth)

        except ImportError:
            # pyyaml 未安装，跳过配置文件加载
            pass
        except Exception as e:
            # 其他错误，记录但继续运行
            print(f"加载配置文件失败: {e}")

    def get_contradiction_config(self) -> Dict[str, Any]:
        """获取矛盾检测配置"""
        return {
            'change_threshold_pct': self.contradiction_thresholds.change_threshold_pct,
            'time_window_hours': self.contradiction_thresholds.time_window_hours,
            'deviation_threshold': self.contradiction_thresholds.deviation_threshold,
            'max_advance_minutes': self.contradiction_thresholds.max_advance_minutes,
            'max_delay_hours': self.contradiction_thresholds.max_delay_hours,
        }

    def get_trend_config(self) -> Dict[str, Any]:
        """获取趋势分析配置"""
        return {
            'std_dev_threshold': self.trend_thresholds.std_dev_threshold,
            'slope_threshold': self.trend_thresholds.slope_threshold,
        }

    def validate(self) -> Dict[str, Any]:
        """验证配置项"""
        errors = []
        warnings = []

        # 验证阈值范围
        if not 0 <= self.contradiction_thresholds.change_threshold_pct <= 10:
            errors.append("矛盾检测变化率阈值应在 0-10 范围内")

        if not 0 < self.contradiction_thresholds.time_window_hours <= 168:
            errors.append("矛盾检测时间窗口应在 1-168 小时范围内")

        if not 0 < self.contradiction_thresholds.deviation_threshold <= 10:
            errors.append("矛盾检测偏离倍数应在 0-10 范围内")

        if not 0 <= self.trend_thresholds.std_dev_threshold <= 10:
            errors.append("趋势分析标准差倍数应在 0-10 范围内")

        # 验证 API 配置
        if self.api_port < 1 or self.api_port > 65535:
            errors.append("API 端口应在 1-65535 范围内")

        # 警告
        if self.mock_mode:
            warnings.append("未配置 API 密钥，将使用模拟模式")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
        }

    def to_dict(self) -> Dict[str, Any]:
        """导出配置为字典"""
        return {
            'api': {
                'model': self.model,
                'mock_mode': self.mock_mode,
                'api_host': self.api_host,
                'api_port': self.api_port,
            },
            'contradiction': {
                'change_threshold_pct': self.contradiction_thresholds.change_threshold_pct,
                'time_window_hours': self.contradiction_thresholds.time_window_hours,
                'deviation_threshold': self.contradiction_thresholds.deviation_threshold,
                'max_advance_minutes': self.contradiction_thresholds.max_advance_minutes,
                'max_delay_hours': self.contradiction_thresholds.max_delay_hours,
            },
            'trend': {
                'std_dev_threshold': self.trend_thresholds.std_dev_threshold,
                'slope_threshold': self.trend_thresholds.slope_threshold,
            },
            'output': {
                'output_dir': self.output_dir,
                'format': self.output_format,
            },
            'logging': {
                'level': self.log_level,
                'dir': self.log_dir,
            },
            'privacy': {
                'mask_patient_id': self.mask_patient_id,
                'mask_name': self.mask_name,
                'mask_date_of_birth': self.mask_date_of_birth,
            },
        }


def get_config() -> Config:
    """获取全局配置实例"""
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance


def reload_config():
    """重新加载配置"""
    global _config_instance
    _config_instance = Config()
    return _config_instance


if __name__ == '__main__':
    # 测试配置管理
    config = get_config()

    print("=== 配置信息 ===")
    print(f"Mock 模式: {config.mock_mode}")
    print(f"矛盾检测阈值: {config.contradiction_thresholds}")
    print(f"趋势分析阈值: {config.trend_thresholds}")
    print(f"输出目录: {config.output_dir}")

    # 验证配置
    validation = config.validate()
    print(f"\n=== 配置验证 ===")
    print(f"有效: {validation['valid']}")
    print(f"错误: {validation['errors']}")
    print(f"警告: {validation['warnings']}")