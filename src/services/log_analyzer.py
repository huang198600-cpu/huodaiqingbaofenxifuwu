# src/services/log_analyzer.py
"""
日志分析服务

分析系统日志，生成统计和优化建议。
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import TenderTable, async_session_maker

logger = logging.getLogger(__name__)


class AnalysisStats(BaseModel):
    """分析统计"""
    total_processed: int
    total_passed: int
    total_rejected: int
    level_a_count: int
    level_b_count: int
    avg_confidence: float
    avg_relevance: float

    @property
    def pass_rate(self) -> float:
        """计算通过率"""
        if self.total_processed == 0:
            return 0.0
        return round(self.total_passed / self.total_processed * 100, 2)


class RejectionPattern(BaseModel):
    """拒绝模式"""
    reason: str
    count: int
    percentage: float
    trend: str  # increasing/decreasing/stable


class OptimizationSuggestion(BaseModel):
    """优化建议"""
    category: str
    priority: str  # high/medium/low
    description: str
    impact: str
    action: str


class LogAnalyzer:
    """日志分析器"""

    def __init__(self, session: Optional[AsyncSession] = None):
        self.session = session

    async def _get_session(self) -> AsyncSession:
        """获取数据库会话"""
        if self.session:
            return self.session
        return async_session_maker()

    async def analyze_period(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> AnalysisStats:
        """
        分析指定时间段的数据

        Args:
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            AnalysisStats
        """
        async with await self._get_session() as session:
            # 总数
            total_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.analyzed_at <= end_time
                )
            )
            total_result = await session.execute(total_stmt)
            total_processed = total_result.scalar() or 0

            # 通过数 (A级 + B级)
            passed_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.analyzed_at <= end_time,
                    TenderTable.quality_level.in_(["A", "B"])
                )
            )
            passed_result = await session.execute(passed_stmt)
            total_passed = passed_result.scalar() or 0

            # 拒绝数
            total_rejected = total_processed - total_passed

            # A级数
            level_a_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.analyzed_at <= end_time,
                    TenderTable.quality_level == "A"
                )
            )
            level_a_result = await session.execute(level_a_stmt)
            level_a_count = level_a_result.scalar() or 0

            # B级数
            level_b_count = total_passed - level_a_count

            # 平均置信度
            avg_conf_stmt = select(func.avg(TenderTable.ai_confidence)).select_from(
                TenderTable
            ).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.analyzed_at <= end_time,
                    TenderTable.ai_confidence.isnot(None)
                )
            )
            avg_conf_result = await session.execute(avg_conf_stmt)
            avg_confidence = float(avg_conf_result.scalar() or 0)

            # 平均相关性
            avg_rel_stmt = select(func.avg(TenderTable.ai_relevance_score)).select_from(
                TenderTable
            ).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.analyzed_at <= end_time,
                    TenderTable.ai_relevance_score.isnot(None)
                )
            )
            avg_rel_result = await session.execute(avg_rel_stmt)
            avg_relevance = float(avg_rel_result.scalar() or 0)

            return AnalysisStats(
                total_processed=total_processed,
                total_passed=total_passed,
                total_rejected=total_rejected,
                level_a_count=level_a_count,
                level_b_count=level_b_count,
                avg_confidence=round(avg_confidence, 2),
                avg_relevance=round(avg_relevance, 2)
            )

    async def get_rejection_patterns(self, hours: int = 24) -> List[RejectionPattern]:
        """
        获取拒绝模式

        Args:
            hours: 分析最近N小时

        Returns:
            List[RejectionPattern]
        """
        # 由于拒绝原因存储在日志而非数据库，这里基于C级数据推断
        start_time = datetime.now() - timedelta(hours=hours)

        async with await self._get_session() as session:
            # 获取C级记录
            stmt = select(TenderTable).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.quality_level == "C"
                )
            )
            result = await session.execute(stmt)
            rejected = result.scalars().all()

            # 统计拒绝原因
            # 由于没有单独存储拒绝原因，基于特征推断
            patterns = {}

            for tender in rejected:
                # 根据特征判断拒绝原因
                if tender.is_logistics_company:
                    reason = "是货代/物流公司"
                elif tender.ai_relevance_score and tender.ai_relevance_score < 60:
                    reason = f"相关性过低({tender.ai_relevance_score}<60)"
                elif tender.ai_confidence and tender.ai_confidence < 70:
                    reason = f"置信度过低({tender.ai_confidence}<70)"
                else:
                    reason = "其他原因"

                patterns[reason] = patterns.get(reason, 0) + 1

            total = len(rejected) if rejected else 1  # 避免除零

            return [
                RejectionPattern(
                    reason=reason,
                    count=count,
                    percentage=round(count / total * 100, 2),
                    trend="stable"  # 需要历史数据才能计算趋势
                )
                for reason, count in sorted(patterns.items(), key=lambda x: -x[1])
            ]

    async def generate_suggestions(self, hours: int = 24) -> List[OptimizationSuggestion]:
        """
        生成优化建议

        Args:
            hours: 分析最近N小时

        Returns:
            List[OptimizationSuggestion]
        """
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)

        stats = await self.analyze_period(start_time, end_time)
        patterns = await self.get_rejection_patterns(hours)

        suggestions = []

        # 基于统计生成建议
        if stats.total_processed == 0:
            suggestions.append(OptimizationSuggestion(
                category="数据采集",
                priority="high",
                description="近期无数据采集",
                impact="无法生成分析报告",
                action="检查采集任务是否正常运行"
            ))
            return suggestions

        # 通过率过低
        if stats.pass_rate < 30:
            suggestions.append(OptimizationSuggestion(
                category="采集策略",
                priority="high",
                description=f"通过率过低 ({stats.pass_rate}%)",
                impact="大量无效数据浪费资源",
                action="调整采集关键词，聚焦高质量数据源"
            ))

        # 货代公司占比过高
        for pattern in patterns:
            if "货代" in pattern.reason and pattern.percentage > 40:
                suggestions.append(OptimizationSuggestion(
                    category="关键词优化",
                    priority="high",
                    description=f"货代公司占比过高 ({pattern.percentage}%)",
                    impact="过滤效率低",
                    action="添加更多制造企业关键词，排除货代相关词"
                ))
                break

        # 平均置信度过低
        if stats.avg_confidence < 75:
            suggestions.append(OptimizationSuggestion(
                category="AI分析",
                priority="medium",
                description=f"平均置信度较低 ({stats.avg_confidence})",
                impact="可能遗漏有效招标",
                action="检查AI分析提示词，提高分析准确性"
            ))

        # A级占比过低
        if stats.total_passed > 0:
            a_rate = stats.level_a_count / stats.total_passed * 100
            if a_rate < 50:
                suggestions.append(OptimizationSuggestion(
                    category="质量提升",
                    priority="medium",
                    description=f"A级招标占比低 ({a_rate:.1f}%)",
                    impact="需要更多人工审核",
                    action="优化联系方式提取，提高信息完整性"
                ))

        # B级过多
        if stats.level_b_count > stats.level_a_count:
            suggestions.append(OptimizationSuggestion(
                category="数据处理",
                priority="low",
                description="B级招标多于A级",
                impact="增加人工审核工作量",
                action="检查联系方式提取和置信度计算逻辑"
            ))

        return suggestions

    def _calculate_trend(self, values: List[int]) -> str:
        """
        计算趋势

        Args:
            values: 数值列表（时间顺序）

        Returns:
            increasing/decreasing/stable
        """
        if len(values) < 2:
            return "stable"

        # 简单趋势判断：比较前后两半的平均值
        mid = len(values) // 2
        first_half_avg = sum(values[:mid]) / mid if mid > 0 else 0
        second_half_avg = sum(values[mid:]) / (len(values) - mid) if len(values) > mid else 0

        diff_percent = (second_half_avg - first_half_avg) / first_half_avg * 100 if first_half_avg > 0 else 0

        if diff_percent > 10:
            return "increasing"
        elif diff_percent < -10:
            return "decreasing"
        else:
            return "stable"

    async def generate_daily_report(self) -> Dict[str, Any]:
        """
        生成每日报告

        Returns:
            完整的每日报告数据
        """
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=24)

        stats = await self.analyze_period(start_time, end_time)
        patterns = await self.get_rejection_patterns(hours=24)
        suggestions = await self.generate_suggestions(hours=24)

        return {
            "report_time": end_time.isoformat(),
            "period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "statistics": stats.model_dump(),
            "rejection_patterns": [p.model_dump() for p in patterns],
            "suggestions": [s.model_dump() for s in suggestions],
            "summary": self._generate_summary(stats, patterns)
        }

    def _generate_summary(self, stats: AnalysisStats, patterns: List[RejectionPattern]) -> str:
        """生成报告摘要"""
        if stats.total_processed == 0:
            return "今日暂无数据采集"

        summary_parts = [
            f"今日处理 {stats.total_processed} 条招标",
            f"通过 {stats.total_passed} 条(通过率 {stats.pass_rate}%)",
            f"A级 {stats.level_a_count} 条，B级 {stats.level_b_count} 条",
            f"平均置信度 {stats.avg_confidence}"
        ]

        if patterns:
            top_pattern = patterns[0]
            summary_parts.append(f"主要拒绝原因: {top_pattern.reason}({top_pattern.percentage}%)")

        return "。".join(summary_parts)
