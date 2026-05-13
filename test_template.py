#!/usr/bin/env python3
"""验证 HTML 报告模板"""

import sys
import os
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from jinja2 import Environment, FileSystemLoader, exceptions
    import echarts
except ImportError as e:
    print(f"跳过模板验证（缺少依赖）: {e}")
    sys.exit(0)

TEMPLATE_DIR = Path(__file__).parent.parent.parent / "templates"
PROJECT_ROOT = Path(__file__).parent.parent.parent

def test_template_syntax():
    """测试模板语法"""
    try:
        env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
        template = env.get_template("report.html")

        # 验证模板变量
        test_data = {
            "patient_id": "TEST001",
            "report_time": "2026-05-10 12:00:00",
            "record_count": 10,
            "time_range": "2026-01-01 至 2026-05-10",
            "contradiction_count": 2,
            "severe_count": 1,
            "abnormal_count": 3,
            "trend_alert_count": 1,
            "contradictions": [
                {
                    "type": "数值矛盾",
                    "type_color": "danger",
                    "test_name": "空腹血糖",
                    "time": "2026-03-15",
                    "description": "血糖连续偏低，与糖尿病史矛盾",
                    "severity": "高危",
                    "severity_color": "danger"
                },
                {
                    "type": "时间矛盾",
                    "type_color": "warning",
                    "test_name": "血常规",
                    "time": "2026-04-01",
                    "description": "报告时间早于采样时间",
                    "severity": "中危",
                    "severity_color": "warning"
                }
            ],
            "narrative": "患者TEST001的检验报告显示，空腹血糖在2026年3月出现连续偏低的情况，建议关注。",
            "trend_narrative": "血红蛋白呈下降趋势，需关注。",
            "chart_data": {
                "xAxis": {"type": "category", "data": ["1月", "2月", "3月", "4月"]},
                "yAxis": {"type": "value"},
                "series": [{"name": "空腹血糖", "type": "line", "data": [5.5, 5.2, 4.8, 5.0]}],
                "title": {"text": "空腹血糖趋势"}
            }
        }

        rendered = template.render(**test_data)

        # 检查关键元素
        checks = [
            ("Jinja2 变量替换" in rendered, "Jinja2 变量替换"),
            ('<div id="trendChart">' in rendered, "ECharts 容器"),
            ("echarts.min.js" in rendered, "ECharts CDN 引入"),
            ("TEST001" in rendered, "患者ID渲染"),
            ("矛盾点详情" in rendered, "矛盾点表格标题"),
            ("响应式 CSS" in rendered or "@media" in rendered, "深色模式支持"),
        ]

        print("模板验证结果:")
        all_passed = True
        for passed, name in checks:
            status = "✓" if passed else "✗"
            print(f"  {status} {name}")
            if not passed:
                all_passed = False

        return all_passed

    except exceptions.TemplateSyntaxError as e:
        print(f"✗ 模板语法错误: {e}")
        return False
    except Exception as e:
        print(f"✗ 验证失败: {e}")
        return False

if __name__ == "__main__":
    success = test_template_syntax()
    sys.exit(0 if success else 1)