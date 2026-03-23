# src/processors/quality_filter.py
"""
质量过滤器 - 对AI分析结果进行质量过滤和分级

过滤规则：
1. is_logistics_company = true → 直接丢弃
2. relevance_score < 60 → 直接丢弃
3. confidence < 70 → 标记"待人工审核"（B级）
4. contact = null → 降低优先级（B级）
5. deadline < 今天 → 直接丢弃（已过期）

分级：
- A级（自动推送）：confidence>=80, 有联系方式, 未过期
- B级（人工审核）：confidence 70-80, 或联系方式缺失
- C级（丢弃）：confidence<70 或 同行 或 不相关
"""

import logging
from enum import Enum
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from src.services.ai_analyzer import TenderAnalysisResult

logger = logging.getLogger(__name__)


class QualityLevel(str, Enum):
    """质量等级"""
    A = "A"  # 自动推送
    B = "B"  # 人工审核
    C = "C"  # 丢弃


class FilterResult(BaseModel):
    """过滤结果"""
    passed: bool
    level: QualityLevel
    reject_reasons: List[str] = []
    warnings: List[str] = []


class QualityFilter:
    """质量过滤器"""

    # 配置阈值
    MIN_RELEVANCE_SCORE = 60
    MIN_CONFIDENCE = 70
    HIGH_CONFIDENCE = 80

    def filter(self, analysis_result: TenderAnalysisResult) -> FilterResult:
        """
        过滤分析结果

        Args:
            analysis_result: AI分析结果

        Returns:
            FilterResult
        """
        reject_reasons = []
        warnings = []

        # 规则1: 同行过滤
        if analysis_result.is_logistics_company:
            reject_reasons.append("是货代/物流公司")

        # 规则2: 相关性过滤
        if analysis_result.relevance_score < self.MIN_RELEVANCE_SCORE:
            reject_reasons.append(
                f"相关性过低({analysis_result.relevance_score}<{self.MIN_RELEVANCE_SCORE})"
            )

        # 规则3: 过期过滤
        if analysis_result.deadline and analysis_result.deadline < datetime.now():
            reject_reasons.append("已过期")

        # 有拒绝原因，直接丢弃
        if reject_reasons:
            logger.debug(
                f"招标被拒绝: {analysis_result.summary[:20]} - {reject_reasons}"
            )
            return FilterResult(
                passed=False,
                level=QualityLevel.C,
                reject_reasons=reject_reasons,
                warnings=warnings
            )

        # 分级判断
        level = QualityLevel.A

        # 规则4: 低置信度降级
        if analysis_result.confidence < self.HIGH_CONFIDENCE:
            level = QualityLevel.B
            warnings.append(f"置信度较低({analysis_result.confidence})")

        # 规则5: 缺少联系方式降级
        if not analysis_result.contact or not analysis_result.contact.phone:
            level = QualityLevel.B
            warnings.append("联系方式缺失")

        if level == QualityLevel.A:
            logger.info(
                f"招标通过(A级): {analysis_result.summary[:30]} "
                f"置信度={analysis_result.confidence}"
            )
        else:
            logger.info(
                f"招标通过(B级): {analysis_result.summary[:30]} "
                f"警告={warnings}"
            )

        return FilterResult(
            passed=True,
            level=level,
            reject_reasons=reject_reasons,
            warnings=warnings
        )

    def filter_batch(self, results: List[TenderAnalysisResult]) -> dict:
        """
        批量过滤

        Args:
            results: AI分析结果列表

        Returns:
            {
                "total": int,
                "passed": int,
                "rejected": int,
                "level_a": int,
                "level_b": int,
                "results": [FilterResult, ...]
            }
        """
        passed = []
        rejected = []
        level_a = []
        level_b = []
        filter_results = []

        for result in results:
            filter_result = self.filter(result)
            filter_results.append(filter_result)

            if filter_result.passed:
                passed.append(filter_result)
                if filter_result.level == QualityLevel.A:
                    level_a.append(filter_result)
                else:
                    level_b.append(filter_result)
            else:
                rejected.append(filter_result)

        logger.info(
            f"批量过滤完成: 总数={len(results)} "
            f"通过={len(passed)}(A级={len(level_a)}, B级={len(level_b)}) "
            f"拒绝={len(rejected)}"
        )

        return {
            "total": len(results),
            "passed": len(passed),
            "rejected": len(rejected),
            "level_a": len(level_a),
            "level_b": len(level_b),
            "results": filter_results
        }
