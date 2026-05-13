"""
严重性评分引擎测试
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from severity_scorer import SeverityScorer, ContradictionItem, SeverityLevel


class TestSeverityScorer:
    """严重性评分引擎测试类"""

    @pytest.fixture
    def scorer(self):
        """创建评分器实例"""
        return SeverityScorer()

    def test_initialization(self, scorer):
        """测试评分器初始化"""
        assert scorer is not None
        assert scorer.weights is not None

    def test_blood_culture_positive_no_antibiotic(self, scorer):
        """测试血培养阳性但未开抗生素的高危评分"""
        contradiction = ContradictionItem(
            contradiction_type="logical",
            test_code="BC",
            test_name="血培养",
            patient_id="P001",
            sample_time="2024-01-15 10:00:00",
            description="血培养阳性，但未开具抗生素",
            confidence=0.95,
            details={}
        )

        result = scorer.score_contradiction(contradiction)
        assert result.score >= 85
        assert result.level in [SeverityLevel.CRITICAL, SeverityLevel.HIGH]
        assert any("抗生素" in f for f in result.factors)

    def test_temporal_contradiction_report_before_sample(self, scorer):
        """测试报告时间早于采样时间的高危评分（基础分50+时间矛盾70=120，截断100）"""
        contradiction = ContradictionItem(
            contradiction_type="temporal",
            test_code="GLU",
            test_name="血糖",
            patient_id="P002",
            sample_time="2024-01-15 10:00:00",
            description="报告时间早于采样时间",
            confidence=0.85,
            details={"time_diff_hours": -2}
        )

        result = scorer.score_contradiction(contradiction)
        assert result.score == 100  # 50 + 70 = 120，截断到100
        assert result.level == SeverityLevel.CRITICAL

    def test_numerical_contradiction_extreme_deviation(self, scorer):
        """测试数值极端偏离的高分评分（危急值+大幅波动）"""
        contradiction = ContradictionItem(
            contradiction_type="numerical",
            test_code="GLU",
            test_name="血糖",
            patient_id="P003",
            sample_time="2024-01-15 10:00:00",
            description="血糖值前后矛盾",
            confidence=0.9,
            details={"deviation": 3.5, "absolute_change": 60}
        )

        result = scorer.score_contradiction(contradiction)
        assert result.score == 100  # 50(base) + 80(extreme deviation for critical value) = 130, capped to 100
        assert result.level == SeverityLevel.CRITICAL

    def test_numerical_contradiction_minor_deviation(self, scorer):
        """测试数值轻微波动的评分（WBC非危急值，deviation 0.8<1，base 50 + 20 = 70）"""
        contradiction = ContradictionItem(
            contradiction_type="numerical",
            test_code="WBC",
            test_name="白细胞计数",
            patient_id="P004",
            sample_time="2024-01-15 10:00:00",
            description="白细胞轻微波动",
            confidence=0.6,
            details={"deviation": 0.8, "absolute_change": 10}
        )

        result = scorer.score_contradiction(contradiction)
        assert result.score == 70  # base 50 + 20(minor deviation) = 70
        assert result.level == SeverityLevel.HIGH  # 50-69 is MEDIUM, but 70 >= 70 so HIGH

    def test_reference_range_violation_moderate(self, scorer):
        """测试参考范围中度违背的高分评分（50+55=105，截断100）"""
        contradiction = ContradictionItem(
            contradiction_type="reference_range",
            test_code="ALT",
            test_name="谷丙转氨酶",
            patient_id="P005",
            sample_time="2024-01-15 10:00:00",
            description="谷丙转氨酶超出参考范围上限1.5倍",
            confidence=0.85,
            details={"exceeding_ratio": 1.5}
        )

        result = scorer.score_contradiction(contradiction)
        assert result.score == 100  # 50 + 55 = 105, capped to 100
        assert result.level == SeverityLevel.CRITICAL  # >= 90 is CRITICAL

    def test_score_batch(self, scorer):
        """测试批量评分"""
        contradictions = [
            ContradictionItem(
                contradiction_type="logical",
                test_code="BC",
                test_name="血培养",
                patient_id="P001",
                sample_time="2024-01-15 10:00:00",
                description="血培养阳性，但未开具抗生素",
                confidence=0.95,
                details={}
            ),
            ContradictionItem(
                contradiction_type="numerical",
                test_code="WBC",
                test_name="白细胞计数",
                patient_id="P002",
                sample_time="2024-01-15 10:00:00",
                description="白细胞轻微波动",
                confidence=0.6,
                details={"deviation": 0.8, "absolute_change": 10}
            ),
        ]

        results = scorer.score_batch(contradictions)
        assert len(results) == 2
        assert results[0].score >= results[1].score  # 血培养应该分数更高

    def test_get_priority_sorted(self, scorer):
        """测试按优先级排序"""
        contradictions = [
            ContradictionItem(
                contradiction_type="numerical",
                test_code="WBC",
                test_name="白细胞计数",
                patient_id="P001",
                sample_time="2024-01-15 10:00:00",
                description="白细胞轻微波动",
                confidence=0.6,
                details={"deviation": 0.8}
            ),
            ContradictionItem(
                contradiction_type="logical",
                test_code="BC",
                test_name="血培养",
                patient_id="P002",
                sample_time="2024-01-15 10:00:00",
                description="血培养阳性，但未开具抗生素",
                confidence=0.95,
                details={}
            ),
        ]

        sorted_results = scorer.get_priority_sorted(contradictions)
        assert len(sorted_results) == 2
        assert sorted_results[0][1].score >= sorted_results[1][1].score  # 血培养应该在前面


if __name__ == "__main__":
    pytest.main([__file__, "-v"])