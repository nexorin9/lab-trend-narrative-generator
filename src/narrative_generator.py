"""
LLM 叙事生成器 - 生成矛盾点叙事和趋势摘要
"""
import os
import json
import re
from typing import List, Dict, Optional, Generator, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from contradiction_engine import Contradiction, ContradictionType, SeverityLevel
from trend_analyzer import TrendSummary
from exceptions import NarrativeGenerationError


class FeedbackTone(Enum):
    """反馈语气枚举"""
    SERIOUS = "serious"      # 严肃：用于高危矛盾
    MODERATE = "moderate"   # 温和：用于一般关注
    NEUTRAL = "neutral"     # 中性：用于常规提示


@dataclass
class NarrativeResult:
    """叙事结果"""
    content: str
    model: str
    tokens_used: int
    success: bool
    error: Optional[str] = None

    def to_dict(self) -> Dict:
        return {
            'content': self.content,
            'model': self.model,
            'tokens_used': self.tokens_used,
            'success': self.success,
            'error': self.error,
        }


@dataclass
class ToneConfig:
    """语气配置"""
    serious_prefix: str = "【需重点关注】"
    moderate_prefix: str = "【建议关注】"
    neutral_prefix: str = "【提示】"
    # 禁止用语模式（医疗合规）
    prohibited_patterns: List[str] = field(default_factory=lambda: [
        r"诊断", r"确诊", r"治疗方案", r"用药建议",
        r"疾病", r"病变", r"癌变", r"转移",
        r"预后", r"死亡风险", r"预期寿命"
    ])


class NarrativeGenerator:
    """LLM 叙事生成器"""

    # 医疗合规 prompt 模板
    CONTRADICTION_NARRATIVE_TEMPLATE = """您是一位专业的医疗数据分析师。请根据以下检验矛盾点信息，生成一段专业、客观、中立的描述。

【矛盾点信息】
{contradiction_info}

【语气风格】
{tone_instruction}

【要求】
1. 仅描述观察到的数据矛盾现象，不做诊断性结论
2. 使用中性、专业的语言，如"建议关注"、"建议核实"而非"发现错误"、"存在问题"
3. 保持医疗合规表述，不过度诊断
4. 语言简洁明了，便于医务人员理解
5. 如有必要，可提及需要进一步核实的原因
6. 禁止使用诊断性语言（如"确诊"、"疾病"、"治疗方案"等）

请生成一段叙事摘要："""

    TREND_NARRATIVE_TEMPLATE = """您是一位专业的医疗数据分析师。请根据以下检验趋势信息，生成一段专业、客观的分析描述。

【趋势摘要信息】
{trend_info}

【要求】
1. 仅描述数据变化趋势，不做诊断性结论
2. 使用中性、专业的语言
3. 保持医疗合规表述
4. 突出关键发现和需要关注的点
5. 如有拐点或异常波动，请特别说明

请生成一段趋势分析叙事："""

    PATIENT_SUMMARY_TEMPLATE = """您是一位专业的医疗数据分析师。请根据以下患者检验记录，生成一段简洁的汇总描述。

【患者信息】
患者ID: {patient_id}
检验记录数: {record_count}
检验项目: {test_codes}

【关键发现】
{key_findings}

【要求】
1. 生成30-50字左右的简洁摘要
2. 突出需要关注的项目
3. 使用中性、专业的语言
4. 保持医疗合规表述

请生成汇总叙事："""

    # Mock 叙事（无 API key 时使用）
    MOCK_CONTRADICTION_NARRATIVES = [
        "检验结果显示部分指标存在前后不一致的情况，建议关注近期检验结果，如有异常请及时与临床医生沟通。",
        "检测到检验数据中存在数值波动，建议结合临床症状综合判断，必要时可进行复检。",
        "部分检验项目的历史记录显示一定差异，建议持续监测以确认趋势。",
    ]

    MOCK_TREND_NARRATIVES = [
        "该检验项目近期呈{趋势}，变化幅度在合理范围内，请持续关注。",
        "检验指标趋势分析显示{趋势}，建议结合其他检查结果综合评估。",
        "根据历史检验数据，该指标整体{趋势}，建议定期复查以监测变化。",
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514",
        tone_config: Optional[ToneConfig] = None
    ):
        """
        Args:
            api_key: API 密钥（支持 OPENAI_API_KEY 或 ANTHROPIC_API_KEY）
            model: 使用的模型
            tone_config: 语气配置，默认为标准配置
        """
        self.api_key = api_key or os.environ.get('OPENAI_API_KEY') or os.environ.get('ANTHROPIC_API_KEY')
        self.model = model
        self.mock_mode = not bool(self.api_key)
        self.tone_config = tone_config or ToneConfig()

    def set_tone(self, tone: FeedbackTone) -> None:
        """设置反馈语气"""
        self._current_tone = tone

    def _get_tone_instruction(self, tone: FeedbackTone) -> str:
        """获取语气指示"""
        tone_instructions = {
            FeedbackTone.SERIOUS: "语气严肃，突出需要重点关注的矛盾点，便于医务人员快速识别高危情况。",
            FeedbackTone.MODERATE: "语气温和，以建议为主，不过度渲染问题的严重性。",
            FeedbackTone.NEUTRAL: "语气中性，客观陈述观察到的现象，不带有情感色彩。"
        }
        return tone_instructions.get(tone, tone_instructions[FeedbackTone.NEUTRAL])

    def _validate_medical_compliance(self, text: str) -> tuple[bool, List[str]]:
        """
        验证医疗合规性

        Returns:
            (is_valid, violated_patterns): 是否合规，违反的模式列表
        """
        violated = []
        for pattern in self.tone_config.prohibited_patterns:
            if re.search(pattern, text):
                violated.append(pattern)
        return len(violated) == 0, violated

    def _sanitize_output(self, text: str) -> str:
        """清理输出中的不合规用语"""
        result = text
        for pattern in self.tone_config.prohibited_patterns:
            result = re.sub(pattern, "关注", result)
        return result

    def generate_contradiction_narrative(
        self,
        contradictions: List[Contradiction],
        tone: FeedbackTone = FeedbackTone.NEUTRAL
    ) -> NarrativeResult:
        """生成矛盾点叙事

        Args:
            contradictions: 矛盾点列表
            tone: 反馈语气，默认中性
        """
        if not contradictions:
            return NarrativeResult(
                content="未检测到明显矛盾点。",
                model="none",
                tokens_used=0,
                success=True
            )

        if self.mock_mode:
            return self._generate_mock_contradiction_narrative(contradictions)

        # 根据矛盾严重性自动调整语气
        high_count = len([c for c in contradictions if c.severity == SeverityLevel.HIGH])
        if high_count > 0 and tone == FeedbackTone.NEUTRAL:
            tone = FeedbackTone.SERIOUS

        return self._call_llm(
            system_prompt="您是一位专业的医疗数据分析师，擅长生成客观、中立的检验数据分析描述。",
            user_prompt=self.CONTRADICTION_NARRATIVE_TEMPLATE.format(
                contradiction_info=self._format_contradictions(contradictions),
                tone_instruction=self._get_tone_instruction(tone)
            )
        )

    def generate_trend_narrative(self, trend_summary: TrendSummary) -> NarrativeResult:
        """生成趋势摘要叙事"""
        if self.mock_mode:
            return self._generate_mock_trend_narrative(trend_summary)

        return self._call_llm(
            system_prompt="您是一位专业的医疗数据分析师，擅长生成客观、中立的检验数据趋势分析描述。",
            user_prompt=self.TREND_NARRATIVE_TEMPLATE.format(
                trend_info=self._format_trend(trend_summary)
            )
        )

    def generate_patient_summary(
        self,
        patient_id: str,
        record_count: int,
        test_codes: List[str],
        contradictions: List[Contradiction],
        trends: List[TrendSummary]
    ) -> NarrativeResult:
        """生成患者检验汇总叙事"""
        key_findings = []

        # 矛盾点
        if contradictions:
            high_severity = [c for c in contradictions if c.severity == SeverityLevel.HIGH]
            if high_severity:
                key_findings.append(f"存在 {len(high_severity)} 项高危矛盾点需要关注")
            else:
                key_findings.append(f"存在 {len(contradictions)} 项矛盾点建议关注")

        # 趋势
        for trend in trends:
            if trend.direction.value in ['up', 'down'] and len(trend.inflexion_points) > 0:
                key_findings.append(f"{trend.test_name} 存在异常波动")

        if not key_findings:
            key_findings.append("各检验指标整体在正常范围内")

        if self.mock_mode:
            content = f"患者 {patient_id} 共进行 {record_count} 项检验，涉及 {len(test_codes)} 个检验项目。{' '.join(key_findings)}。"
            return NarrativeResult(
                content=content,
                model="mock",
                tokens_used=0,
                success=True
            )

        return self._call_llm(
            system_prompt="您是一位专业的医疗数据分析师，擅长生成简洁、准确的患者检验汇总描述。",
            user_prompt=self.PATIENT_SUMMARY_TEMPLATE.format(
                patient_id=patient_id,
                record_count=record_count,
                test_codes=', '.join(test_codes),
                key_findings='; '.join(key_findings)
            )
        )

    def _generate_mock_contradiction_narrative(
        self,
        contradictions: List[Contradiction]
    ) -> NarrativeResult:
        """生成模拟矛盾点叙事"""
        high_count = len([c for c in contradictions if c.severity == SeverityLevel.HIGH])
        medium_count = len([c for c in contradictions if c.severity == SeverityLevel.MEDIUM])

        if high_count > 0:
            content = f"检测到 {high_count} 项高危矛盾点和 {medium_count} 项中危矛盾点，建议优先关注高危项目，核实检验记录准确性。"
        else:
            content = f"检测到 {len(contradictions)} 项需要关注的矛盾点，主要为中低级别，建议结合临床情况综合判断。"

        return NarrativeResult(
            content=content,
            model="mock",
            tokens_used=0,
            success=True
        )

    def _generate_mock_trend_narrative(
        self,
        trend_summary: TrendSummary
    ) -> NarrativeResult:
        """生成模拟趋势叙事"""
        direction_text = {
            'up': '上升趋势',
            'down': '下降趋势',
            'stable': '保持平稳',
            'fluctuate': '波动较大'
        }

        content = f"{trend_summary.test_name} 整体呈{direction_text.get(trend_summary.direction.value, '无明显变化')}，"
        content += f"变化率 {trend_summary.change_rate:.1f}%，"
        content += f"共 {trend_summary.record_count} 次检验记录。"

        if trend_summary.inflexion_points:
            content += f"其中检测到 {len(trend_summary.inflexion_points)} 个异常拐点，建议关注。"

        return NarrativeResult(
            content=content,
            model="mock",
            tokens_used=0,
            success=True
        )

    def _format_contradictions(self, contradictions: List[Contradiction]) -> str:
        """格式化矛盾点列表"""
        lines = []
        for i, c in enumerate(contradictions, 1):
            lines.append(f"{i}. [{c.severity.value}] {c.test_name} ({c.test_code})")
            lines.append(f"   类型: {c.contradiction_type.value}")
            lines.append(f"   描述: {c.description}")
            lines.append(f"   建议: {c.suggestion}")
            lines.append("")
        return "\n".join(lines)

    def _format_trend(self, trend: TrendSummary) -> str:
        """格式化趋势摘要"""
        return f"""
检验项目: {trend.test_name} ({trend.test_code})
趋势方向: {trend.direction.value}
变化率: {trend.change_rate:.1f}%
记录数量: {trend.record_count}
起始值: {trend.start_value}
结束值: {trend.end_value}
最小值: {trend.min_value}
最大值: {trend.max_value}
异常拐点: {len(trend.inflexion_points)} 个
描述: {trend.description}
"""

    def _call_llm(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> NarrativeResult:
        """调用 LLM API"""
        try:
            # 检查是否有 API key
            openai_key = os.environ.get('OPENAI_API_KEY')
            anthropic_key = os.environ.get('ANTHROPIC_API_KEY')

            if anthropic_key:
                result = self._call_anthropic(anthropic_key, system_prompt, user_prompt)
            elif openai_key:
                result = self._call_openai(openai_key, system_prompt, user_prompt)
            else:
                return NarrativeResult(
                    content="未配置 API 密钥，请设置 OPENAI_API_KEY 或 ANTHROPIC_API_KEY 环境变量",
                    model="none",
                    tokens_used=0,
                    success=False,
                    error="No API key found"
                )

            # 后处理：医疗合规校验
            if result.success and result.content:
                # 清理不合规用语
                result.content = self._sanitize_output(result.content)
                # 验证合规性
                is_valid, violated = self._validate_medical_compliance(result.content)
                if not is_valid:
                    # 如果仍有违规用语，进一步清理
                    for pattern in violated:
                        result.content = result.content.replace(pattern, "关注")
                    result.content = f"【提示】{result.content}"

            return result
        except Exception as e:
            raise NarrativeGenerationError(
                message="叙事生成过程发生错误",
                detail=str(e)
            )

    def _call_anthropic(
        self,
        api_key: str,
        system_prompt: str,
        user_prompt: str
    ) -> NarrativeResult:
        """调用 Anthropic API (Claude)"""
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=api_key)

            response = client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )

            return NarrativeResult(
                content=response.content[0].text,
                model=self.model,
                tokens_used=response.usage.input_tokens + response.usage.output_tokens,
                success=True
            )

        except ImportError:
            return NarrativeResult(
                content="请安装 anthropic 包: pip install anthropic",
                model=self.model,
                tokens_used=0,
                success=False,
                error="Package not installed"
            )
        except Exception as e:
            return NarrativeResult(
                content="",
                model=self.model,
                tokens_used=0,
                success=False,
                error=str(e)
            )

    def _call_openai(
        self,
        api_key: str,
        system_prompt: str,
        user_prompt: str
    ) -> NarrativeResult:
        """调用 OpenAI API"""
        try:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)

            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=1024,
                temperature=0.7
            )

            return NarrativeResult(
                content=response.choices[0].message.content,
                model=self.model,
                tokens_used=response.usage.total_tokens,
                success=True
            )

        except ImportError:
            return NarrativeResult(
                content="请安装 openai 包: pip install openai",
                model=self.model,
                tokens_used=0,
                success=False,
                error="Package not installed"
            )
        except Exception as e:
            return NarrativeResult(
                content="",
                model=self.model,
                tokens_used=0,
                success=False,
                error=str(e)
            )


if __name__ == '__main__':
    # 测试叙事生成器
    from datetime import datetime

    # 测试 mock 模式
    generator = NarrativeGenerator(api_key=None)  # 无 API key，使用 mock

    # 测试矛盾点叙事
    contradiction = Contradiction(
        contradiction_type=ContradictionType.NUMERICAL,
        test_code='GLU',
        test_name='血糖',
        description='血糖值从 12.5 mmol/L 急剧下降至 2.8 mmol/L',
        severity=SeverityLevel.HIGH,
        confidence=0.85,
        records_involved=['1', '2'],
        suggestion='建议核实检验记录'
    )

    result = generator.generate_contradiction_narrative([contradiction])
    print(f"矛盾点叙事: {result.content}")

    # 测试趋势叙事
    from trend_analyzer import TrendSummary, TrendDirection, InflexionPoint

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
    print(f"趋势叙事: {result.content}")