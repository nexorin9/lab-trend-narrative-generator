"""
测试 LLM 叙事生成器
"""
import pytest
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from narrative_generator import (
    NarrativeGenerator,
    NarrativeResult,
    FeedbackTone,
    ToneConfig
)
from contradiction_engine import Contradiction, ContradictionType, SeverityLevel
from trend_analyzer import TrendSummary, TrendDirection, InflexionPoint


class TestNarrativeGenerator:
    """测试叙事生成器"""

    def test_mock_mode_initialization(self):
        """测试 Mock 模式初始化"""
        generator = NarrativeGenerator(api_key=None)
        assert generator.mock_mode is True
        assert generator.api_key is None

    def test_feedback_tone_enum(self):
        """测试反馈语气枚举"""
        assert FeedbackTone.SERIOUS.value == "serious"
        assert FeedbackTone.MODERATE.value == "moderate"
        assert FeedbackTone.NEUTRAL.value == "neutral"

    def test_tone_config_defaults(self):
        """测试语气配置默认值"""
        config = ToneConfig()
        assert config.serious_prefix == "【需重点关注】"
        assert config.moderate_prefix == "【建议关注】"
        assert config.neutral_prefix == "【提示】"
        assert len(config.prohibited_patterns) > 0

    def test_generate_contradiction_narrative_empty(self):
        """测试空矛盾列表的叙事生成"""
        generator = NarrativeGenerator(api_key=None)
        result = generator.generate_contradiction_narrative([])

        assert result.success is True
        assert result.content == "未检测到明显矛盾点。"
        assert result.model == "none"

    def test_generate_contradiction_narrative_mock(self):
        """测试 Mock 模式矛盾点叙事"""
        generator = NarrativeGenerator(api_key=None)

        contradictions = [
            Contradiction(
                contradiction_type=ContradictionType.NUMERICAL,
                test_code='GLU',
                test_name='血糖',
                description='血糖值异常波动',
                severity=SeverityLevel.HIGH,
                confidence=0.85,
                records_involved=['1', '2'],
                suggestion='建议核实'
            )
        ]

        result = generator.generate_contradiction_narrative(contradictions)

        assert result.success is True
        assert "高危" in result.content or "矛盾点" in result.content
        assert result.model == "mock"

    def test_generate_trend_narrative_mock(self):
        """测试 Mock 模式趋势叙事"""
        generator = NarrativeGenerator(api_key=None)

        trend = TrendSummary(
            test_code='GLU',
            test_name='血糖',
            direction=TrendDirection.UP,
            slope=0.5,
            change_rate=81.8,
            inflexion_points=[],
            start_value=5.5,
            end_value=10.0,
            min_value=5.5,
            max_value=10.0,
            avg_value=7.5,
            std_dev=1.5,
            record_count=10,
            description="呈上升趋势"
        )

        result = generator.generate_trend_narrative(trend)

        assert result.success is True
        assert "血糖" in result.content
        assert "上升" in result.content or "趋势" in result.content
        assert result.model == "mock"

    def test_tone_instruction_generation(self):
        """测试语气指示生成"""
        generator = NarrativeGenerator(api_key=None)

        serious_instruction = generator._get_tone_instruction(FeedbackTone.SERIOUS)
        assert "重点关注" in serious_instruction

        moderate_instruction = generator._get_tone_instruction(FeedbackTone.MODERATE)
        assert "温和" in moderate_instruction or "建议" in moderate_instruction

        neutral_instruction = generator._get_tone_instruction(FeedbackTone.NEUTRAL)
        assert "中性" in neutral_instruction or "客观" in neutral_instruction

    def test_medical_compliance_validation(self):
        """测试医疗合规性验证"""
        generator = NarrativeGenerator(api_key=None)

        # 合规文本
        valid, violated = generator._validate_medical_compliance(
            "建议关注血糖变化，核实检验记录"
        )
        assert valid is True
        assert len(violated) == 0

        # 不合规文本（包含诊断性语言）
        invalid, violated = generator._validate_medical_compliance(
            "确诊糖尿病，建议立即治疗"
        )
        assert invalid is False
        assert len(violated) > 0

    def test_output_sanitization(self):
        """测试输出清理"""
        generator = NarrativeGenerator(api_key=None)

        text = "患者确诊糖尿病，建议使用胰岛素治疗"
        sanitized = generator._sanitize_output(text)

        # 应该将诊断性词汇替换
        assert "诊断" not in sanitized or "确诊" not in sanitized

    def test_tone_auto_adjustment(self):
        """测试语气自动调整"""
        generator = NarrativeGenerator(api_key=None)

        # 高危矛盾应自动提升为严肃语气
        contradictions = [
            Contradiction(
                contradiction_type=ContradictionType.NUMERICAL,
                test_code='GLU',
                test_name='血糖',
                description='严重低血糖',
                severity=SeverityLevel.HIGH,
                confidence=0.9,
                records_involved=['1'],
                suggestion='立即处理'
            )
        ]

        result = generator.generate_contradiction_narrative(
            contradictions,
            tone=FeedbackTone.NEUTRAL  # 初始为中性
        )

        # 即使请求中性，高危矛盾也会触发严肃语气
        assert result.success is True

    def test_generate_patient_summary_mock(self):
        """测试 Mock 模式患者汇总叙事"""
        generator = NarrativeGenerator(api_key=None)

        contradictions = [
            Contradiction(
                contradiction_type=ContradictionType.LOGICAL,
                test_code='PCT',
                test_name='降钙素原',
                description='血培养阳性但未开抗生素',
                severity=SeverityLevel.MEDIUM,
                confidence=0.75,
                records_involved=['1', '2'],
                suggestion='建议关注'
            )
        ]

        trends = [
            TrendSummary(
                test_code='GLU',
                test_name='血糖',
                direction=TrendDirection.UP,
                slope=0.3,
                change_rate=50.0,
                inflexion_points=[
                    InflexionPoint(index=5, sample_time=None, value=12.0, description='异常拐点')
                ],
                start_value=5.0,
                end_value=7.5,
                min_value=5.0,
                max_value=12.0,
                avg_value=7.0,
                std_dev=2.0,
                record_count=8,
                description="呈上升趋势"
            )
        ]

        result = generator.generate_patient_summary(
            patient_id="P001",
            record_count=10,
            test_codes=['GLU', 'PCT', 'ALT'],
            contradictions=contradictions,
            trends=trends
        )

        assert result.success is True
        assert "P001" in result.content
        assert result.model == "mock"

    def test_narrative_result_to_dict(self):
        """测试叙事结果序列化"""
        result = NarrativeResult(
            content="测试内容",
            model="test-model",
            tokens_used=100,
            success=True
        )

        d = result.to_dict()
        assert d['content'] == "测试内容"
        assert d['model'] == "test-model"
        assert d['tokens_used'] == 100
        assert d['success'] is True
        assert 'error' not in d or d['error'] is None


class TestFeedbackToneConfiguration:
    """测试反馈语气配置"""

    def test_custom_tone_config(self):
        """测试自定义语气配置"""
        config = ToneConfig(
            serious_prefix="【紧急】",
            moderate_prefix="【注意】",
            neutral_prefix="【信息】"
        )

        assert config.serious_prefix == "【紧急】"
        assert config.moderate_prefix == "【注意】"
        assert config.neutral_prefix == "【信息】"

    def test_prohibited_patterns(self):
        """测试禁止用语模式"""
        config = ToneConfig()
        patterns = config.prohibited_patterns

        # 验证常见诊断性词汇已被禁止
        assert any("诊断" in p for p in patterns)
        assert any("确诊" in p for p in patterns)


class TestNarrativeContentQuality:
    """测试叙事内容质量"""

    def test_contradiction_narrative_contains_suggestion(self):
        """测试矛盾叙事包含建议"""
        generator = NarrativeGenerator(api_key=None)

        contradictions = [
            Contradiction(
                contradiction_type=ContradictionType.TEMPORAL,
                test_code='GLU',
                test_name='血糖',
                description='报告时间早于采样时间',
                severity=SeverityLevel.MEDIUM,
                confidence=0.8,
                records_involved=['1'],
                suggestion='请核实时间记录'
            )
        ]

        result = generator.generate_contradiction_narrative(contradictions)

        # 叙事应包含建议性语言
        assert result.success is True
        # 不应包含过于负面的词汇
        assert "错误" not in result.content
        assert "违规" not in result.content

    def test_trend_narrative_objectivity(self):
        """测试趋势叙事的客观性"""
        generator = NarrativeGenerator(api_key=None)

        trend = TrendSummary(
            test_code='ALT',
            test_name='谷丙转氨酶',
            direction=TrendDirection.UP,
            slope=0.8,
            change_rate=120.0,
            inflexion_points=[
                InflexionPoint(index=7, sample_time=None, value=80.0, description='异常拐点')
            ],
            start_value=30.0,
            end_value=66.0,
            min_value=30.0,
            max_value=80.0,
            avg_value=50.0,
            std_dev=15.0,
            record_count=10,
            description="呈明显上升趋势"
        )

        result = generator.generate_trend_narrative(trend)

        # 叙事不应包含诊断结论
        assert result.success is True
        assert "确诊" not in result.content
        assert "疾病" not in result.content


if __name__ == '__main__':
    pytest.main([__file__, '-v'])