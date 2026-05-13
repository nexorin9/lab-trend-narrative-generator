"""矛盾分类聚合器 - 按矛盾类型、检验项目、科室聚合统计"""
from collections import Counter, defaultdict
from typing import Any, List

from contradiction_engine import Contradiction, ContradictionType


class ContradictionAggregator:
    """矛盾分类聚合器，生成科室级汇总报告"""

    def __init__(self, contradictions: list[Contradiction]):
        self.contradictions = contradictions
        self._type_counter: Counter[str] = Counter()
        self._test_code_counter: Counter[str] = Counter()
        self._department_counter: Counter[str] = Counter()

    def aggregate_by_type(self) -> dict[str, Any]:
        """按矛盾类型统计：数值/逻辑/参考范围/时间"""
        type_stats = defaultdict(list)
        for c in self.contradictions:
            type_stats[c.contradiction_type].append(c)

        result = {
            "numerical": {"count": len(type_stats["numerical"]), "items": type_stats["numerical"]},
            "logical": {"count": len(type_stats["logical"]), "items": type_stats["logical"]},
            "reference_range": {"count": len(type_stats["reference_range"]), "items": type_stats["reference_range"]},
            "temporal": {"count": len(type_stats["temporal"]), "items": type_stats["temporal"]},
        }
        result["_total"] = sum(r["count"] for r in result.values() if isinstance(r, dict) and "count" in r)
        return result

    def aggregate_by_test_code(self) -> dict[str, Any]:
        """按检验项目编码统计矛盾频率"""
        test_stats = defaultdict(list)
        for c in self.contradictions:
            test_stats[c.test_code].append(c)

        result = {
            "by_code": {},
            "top_codes": [],
        }
        for code, items in test_stats.items():
            result["by_code"][code] = {"count": len(items), "items": items}

        sorted_codes = sorted(test_stats.items(), key=lambda x: len(x[1]), reverse=True)
        result["top_codes"] = [
            {"test_code": code, "count": len(items)}
            for code, items in sorted_codes[:3]
        ]
        result["_total"] = len(self.contradictions)
        return result

    def aggregate_by_department(self) -> dict[str, Any]:
        """按开单科室统计矛盾频率（需关联科室字段）"""
        dept_stats = defaultdict(list)
        for c in self.contradictions:
            dept = getattr(c, "department", "unknown")
            dept_stats[dept].append(c)

        result = {
            "by_department": {},
            "top_departments": [],
        }
        for dept, items in dept_stats.items():
            result["by_department"][dept] = {"count": len(items), "items": items}

        sorted_depts = sorted(dept_stats.items(), key=lambda x: len(x[1]), reverse=True)
        result["top_departments"] = [
            {"department": dept, "count": len(items)}
            for dept, items in sorted_depts[:3]
        ]
        result["_total"] = len(self.contradictions)
        return result

    def generate_summary(self) -> dict[str, Any]:
        """生成汇总JSON（含总数、分类统计、TOP3矛盾类型）"""
        type_stats = self.aggregate_by_type()
        test_stats = self.aggregate_by_test_code()
        dept_stats = self.aggregate_by_department()

        total_count = len(self.contradictions)

        # Build type counter for top types
        type_counter = Counter()
        for c in self.contradictions:
            type_counter[c.contradiction_type] += 1

        summary = {
            "total_contradictions": total_count,
            "by_type": {
                "numerical": type_stats["numerical"]["count"],
                "logical": type_stats["logical"]["count"],
                "reference_range": type_stats["reference_range"]["count"],
                "temporal": type_stats["temporal"]["count"],
            },
            "top_contradiction_types": [
                {"type": t.value if hasattr(t, 'value') else str(t), "count": c}
                for t, c in type_counter.most_common(3)
            ],
            "top_test_codes": test_stats["top_codes"],
            "top_departments": dept_stats["top_departments"],
        }

        return summary