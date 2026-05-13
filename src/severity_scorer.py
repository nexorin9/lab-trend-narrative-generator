"""
矛盾严重性评分引擎
对矛盾点进行严重性评分，辅助优先级排序
"""
from typing import Optional, Dict, Any, List
from enum import Enum
from dataclasses import dataclass
from pydantic import BaseModel, Field


class SeverityLevel(str, Enum):
    """严重性等级枚举"""
    CRITICAL = "高危"      # 需要立即处理
    HIGH = "中高危"        # 需要尽快处理
    MEDIUM = "中危"        # 需要关注
    LOW = "低危"           # 提示级别
    INFO = "提示"          # 信息性


class ContradictionType(str, Enum):
    """矛盾类型枚举（与 contradiction_engine.py 一致）"""
    NUMERICAL = "numerical"           # 数值矛盾
    LOGICAL = "logical"              # 逻辑矛盾
    REFERENCE_RANGE = "reference_range"  # 参考范围违背
    TEMPORAL = "temporal"             # 时间矛盾


@dataclass
class ContradictionItem:
    """矛盾点数据结构（与 contradiction_engine.py 输出格式一致）"""
    contradiction_type: str
    test_code: str
    test_name: str
    patient_id: str
    sample_time: str
    description: str
    confidence: float
    details: Optional[Dict[str, Any]] = None


class SeverityScore(BaseModel):
    """严重性评分结果"""
    score: int = Field(ge=0, le=100, description="严重性评分 0-100")
    level: SeverityLevel
    factors: List[str] = Field(default_factory=list, description="评分因素")
    recommendation: str = Field(default="", description="处理建议")


class SeverityScorer:
    """
    矛盾严重性评分引擎

    评分规则：
    - 血培养阳性+未开抗生素 = 高危 (90-100)
    - 时间矛盾（报告时间早于采样时间）= 中危 (60-75)
    - 数值轻微波动 = 低危 (20-40)
    - 参考范围严重违背 = 中高危 (70-85)
    """

    # 默认权重配置
    DEFAULT_WEIGHTS = {
        ContradictionType.LOGICAL: {
            "blood_culture_positive_no_antibiotic": 95,  # 血培养阳性未开抗生素
            "positive_culture_no_treatment": 90,          # 阳性培养无治疗
            "critical_value_no_action": 85,               # 危急值无处理
        },
        ContradictionType.NUMERICAL: {
            "extreme_deviation": 80,      # 极端偏离
            "significant_deviation": 60,  # 显著偏离
            "moderate_deviation": 40,     # 中度偏离
            "minor_deviation": 20,        # 轻微偏离
        },
        ContradictionType.REFERENCE_RANGE: {
            "critical_violation": 75,     # 严重违背
            "moderate_violation": 55,     # 中度违背
            "minor_violation": 30,        # 轻微违背
        },
        ContradictionType.TEMPORAL: {
            "report_before_sample": 70,   # 报告时间早于采样时间
            "significant_delay": 50,      # 显著延迟
            "minor_delay": 25,            # 轻微延迟
        },
    }

    # 危急值列表（需要立即关注的指标）
    CRITICAL_VALUES = {
        "GLU",  # 血糖
        "K",    # 钾
        "NA",   # 钠
        "CA",   # 钙
        "pH",   # pH值
        "HGB",  # 血红蛋白
        "PLT",  # 血小板
    }

    def __init__(self, custom_weights: Optional[Dict[str, Any]] = None):
        """
        初始化评分器

        Args:
            custom_weights: 自定义权重配置（可选）
        """
        self.weights = custom_weights or self.DEFAULT_WEIGHTS

    def score_contradiction(self, contradiction: ContradictionItem) -> SeverityScore:
        """
        对单个矛盾点进行严重性评分

        Args:
            contradiction: 矛盾点对象

        Returns:
            SeverityScore: 严重性评分结果
        """
        contradiction_type = ContradictionType(contradiction.contradiction_type)
        base_score = 50  # 默认基础分数

        factors = []
        score_modifier = 0

        # 1. 逻辑矛盾检测（最高优先级）
        if contradiction_type == ContradictionType.LOGICAL:
            score_modifier, factors = self._score_logical_contradiction(contradiction, factors)

        # 2. 数值矛盾检测
        elif contradiction_type == ContradictionType.NUMERICAL:
            score_modifier, factors = self._score_numerical_contradiction(contradiction, factors)

        # 3. 参考范围违背检测
        elif contradiction_type == ContradictionType.REFERENCE_RANGE:
            score_modifier, factors = self._score_reference_range_contradiction(contradiction, factors)

        # 4. 时间矛盾检测
        elif contradiction_type == ContradictionType.TEMPORAL:
            score_modifier, factors = self._score_temporal_contradiction(contradiction, factors)

        # 计算最终分数
        final_score = min(100, max(0, base_score + score_modifier))

        # 确定严重性等级
        level = self._determine_level(final_score)

        # 生成处理建议
        recommendation = self._generate_recommendation(contradiction, level)

        return SeverityScore(
            score=final_score,
            level=level,
            factors=factors,
            recommendation=recommendation
        )

    def _score_logical_contradiction(self, contradiction: ContradictionItem, factors: List[str]) -> tuple:
        """评分逻辑矛盾"""
        score = 0
        desc_lower = contradiction.description.lower()

        # 血培养阳性未开抗生素 - 最高危
        if "血培养" in contradiction.test_name and "阳性" in contradiction.description:
            score = 95
            factors.append("血培养阳性但无抗生素治疗记录")

        # 阳性培养无处理
        elif "阳性" in contradiction.description and ("未开" in desc_lower or "无" in desc_lower):
            score = max(score, 85)
            factors.append("阳性结果但无相应处理")

        # 危急值无处理
        for cv in self.CRITICAL_VALUES:
            if cv in contradiction.test_code and "无" in desc_lower:
                score = max(score, 80)
                factors.append(f"危急值指标{cv}无处理记录")

        if score == 0:
            score = 60
            factors.append("逻辑异常")

        return score, factors

    def _score_numerical_contradiction(self, contradiction: ContradictionItem, factors: List[str]) -> tuple:
        """评分数值矛盾"""
        score = 0
        details = contradiction.details or {}

        # 检测偏离程度
        deviation = details.get("deviation", 0)  # 偏离百分比
        absolute_change = details.get("absolute_change", 0)

        # 危急值极端偏离
        if contradiction.test_code in self.CRITICAL_VALUES:
            if abs(absolute_change) > 50:  # 超过50%变化
                score = 80
                factors.append(f"危急值指标大幅波动({absolute_change}%)")
            elif abs(absolute_change) > 30:
                score = 65
                factors.append(f"危急值指标显著变化({absolute_change}%)")

        # 根据偏离倍数判断
        if score == 0:
            if deviation > 3:  # 超过3倍
                score = 75
                factors.append(f"数值严重矛盾({deviation}倍标准差)")
            elif deviation > 2:
                score = 55
                factors.append(f"数值显著异常({deviation}倍标准差)")
            elif deviation > 1:
                score = 35
                factors.append(f"数值轻度异常({deviation}倍标准差)")
            else:
                score = 20
                factors.append("数值轻微波动")

        return score, factors

    def _score_reference_range_contradiction(self, contradiction: ContradictionItem, factors: List[str]) -> tuple:
        """评分参考范围违背"""
        score = 0
        details = contradiction.details or {}

        # 获取超出范围的程度
        exceeding_ratio = details.get("exceeding_ratio", 0)  # 超出参考范围的倍数

        if exceeding_ratio > 2:
            score = 75
            factors.append(f"严重偏离参考范围({exceeding_ratio}倍)")
        elif exceeding_ratio > 1:
            score = 55
            factors.append(f"中度偏离参考范围({exceeding_ratio}倍)")
        elif exceeding_ratio > 0.5:
            score = 35
            factors.append(f"轻度偏离参考范围({exceeding_ratio}倍)")
        else:
            score = 25
            factors.append("轻微超出参考范围")

        return score, factors

    def _score_temporal_contradiction(self, contradiction: ContradictionItem, factors: List[str]) -> tuple:
        """评分时间矛盾"""
        score = 0
        details = contradiction.details or {}

        time_diff_hours = details.get("time_diff_hours", 0)

        # 报告时间早于采样时间
        if time_diff_hours < 0:
            score = 70
            factors.append("报告时间早于采样时间（数据可信度存疑）")
        elif time_diff_hours > 48:  # 超过48小时
            score = 45
            factors.append(f"检验报告显著延迟({time_diff_hours}小时)")
        elif time_diff_hours > 24:
            score = 30
            factors.append(f"检验报告轻度延迟({time_diff_hours}小时)")
        else:
            score = 20
            factors.append("时间标记轻微异常")

        return score, factors

    def _determine_level(self, score: int) -> SeverityLevel:
        """根据分数确定严重性等级"""
        if score >= 90:
            return SeverityLevel.CRITICAL
        elif score >= 70:
            return SeverityLevel.HIGH
        elif score >= 50:
            return SeverityLevel.MEDIUM
        elif score >= 30:
            return SeverityLevel.LOW
        else:
            return SeverityLevel.INFO

    def _generate_recommendation(self, contradiction: ContradictionItem, level: SeverityLevel) -> str:
        """生成处理建议"""
        recommendations = {
            SeverityLevel.CRITICAL: f"【高危】建议立即核查{contradiction.test_name}情况，联系主管医生确认处理状态",
            SeverityLevel.HIGH: f"【中高危】建议尽快查看{contradiction.test_name}矛盾详情，确认是否有遗漏处理",
            SeverityLevel.MEDIUM: f"【中危】建议关注{contradiction.test_name}变化趋势，必要时复核",
            SeverityLevel.LOW: f"【低危】{contradiction.test_name}存在轻微矛盾，可作为后续随访关注点",
            SeverityLevel.INFO: f"【提示】{contradiction.test_name}数据存在微小差异，建议留意后续变化"
        }
        return recommendations.get(level, "")

    def score_batch(self, contradictions: List[ContradictionItem]) -> List[SeverityScore]:
        """
        批量评分

        Args:
            contradictions: 矛盾点列表

        Returns:
            List[SeverityScore]: 评分结果列表
        """
        return [self.score_contradiction(c) for c in contradictions]

    def get_priority_sorted(self, contradictions: List[ContradictionItem]) -> List[tuple]:
        """
        获取按严重性排序的矛盾点列表（降序）

        Args:
            contradictions: 矛盾点列表

        Returns:
            List[tuple]: (矛盾点, 评分) 元组列表，按严重性降序排列
        """
        scored = [(c, self.score_contradiction(c)) for c in contradictions]
        scored.sort(key=lambda x: x[1].score, reverse=True)
        return scored