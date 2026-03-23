# src/services/optimization_suggester.py
"""
优化建议生成器

基于数据分析结果，生成可操作的优化建议。
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import TenderTable, async_session_maker

logger = logging.getLogger(__name__)


class SuggestionCategory(str, Enum):
    """建议类别"""
    KEYWORDS = "keywords"      # 关键词优化
    SOURCES = "sources"        # 数据源优化
    FILTERS = "filters"        # 过滤规则优化
    TIMING = "timing"          # 采集时机优化
    AI_MODEL = "ai_model"      # AI模型优化


class SuggestionPriority(str, Enum):
    """建议优先级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @property
    def order(self) -> int:
        """获取排序顺序"""
        return {"low": 0, "medium": 1, "high": 2, "critical": 3}.get(self.value, 0)


class Suggestion(BaseModel):
    """优化建议"""
    category: SuggestionCategory
    priority: SuggestionPriority
    title: str
    description: str
    action: str
    expected_impact: str
    created_at: datetime = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.created_at is None:
            self.created_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "category": self.category.value,
            "priority": self.priority.value,
            "title": self.title,
            "description": self.description,
            "action": self.action,
            "expected_impact": self.expected_impact,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class OptimizationSuggester:
    """优化建议生成器"""

    # 阈值配置
    PASS_RATE_LOW = 30        # 通过率过低阈值
    PASS_RATE_MEDIUM = 50     # 通过率中等阈值
    LOGISTICS_RATIO_HIGH = 40  # 货代比例过高阈值
    CONFIDENCE_LOW = 70       # 置信度过低阈值

    def __init__(self, session: Optional[AsyncSession] = None):
        self.session = session

    async def _get_session(self) -> AsyncSession:
        """获取数据库会话"""
        if self.session:
            return self.session
        return async_session_maker()

    async def _get_stats(self, hours: int = 24) -> Dict[str, Any]:
        """获取统计数据"""
        start_time = datetime.now() - timedelta(hours=hours)

        async with await self._get_session() as session:
            # 总处理数
            total_stmt = select(func.count()).select_from(TenderTable).where(
                TenderTable.analyzed_at >= start_time
            )
            total_result = await session.execute(total_stmt)
            total_processed = total_result.scalar() or 0

            # 通过数
            passed_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.quality_level.in_(["A", "B"])
                )
            )
            passed_result = await session.execute(passed_stmt)
            total_passed = passed_result.scalar() or 0

            # 货代公司数
            logistics_stmt = select(func.count()).select_from(TenderTable).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.is_logistics_company == True
                )
            )
            logistics_result = await session.execute(logistics_stmt)
            logistics_count = logistics_result.scalar() or 0

            # 平均置信度
            avg_conf_stmt = select(func.avg(TenderTable.ai_confidence)).select_from(
                TenderTable
            ).where(
                and_(
                    TenderTable.analyzed_at >= start_time,
                    TenderTable.ai_confidence.isnot(None)
                )
            )
            avg_conf_result = await session.execute(avg_conf_stmt)
            avg_confidence = float(avg_conf_result.scalar() or 0)

            return {
                "total_processed": total_processed,
                "pass_rate": round(total_passed / total_processed * 100, 2) if total_processed > 0 else 0,
                "avg_confidence": round(avg_confidence, 2),
                "logistics_company_ratio": round(logistics_count / total_processed * 100, 2) if total_processed > 0 else 0
            }

    async def generate_suggestions(self, hours: int = 24) -> List[Suggestion]:
        """
        生成优化建议

        Args:
            hours: 分析最近N小时

        Returns:
            List[Suggestion]
        """
        stats = await self._get_stats(hours)
        suggestions = []

        # 无数据处理
        if stats["total_processed"] == 0:
            suggestions.append(Suggestion(
                category=SuggestionCategory.SOURCES,
                priority=SuggestionPriority.CRITICAL,
                title="无数据采集",
                description="近期没有任何招标数据被处理",
                action="检查采集任务是否正常运行，确认网络连接和API配置",
                expected_impact="恢复数据采集，系统恢复正常运行"
            ))
            return suggestions

        # 通过率分析
        pass_rate = stats["pass_rate"]
        if pass_rate < self.PASS_RATE_LOW:
            suggestions.append(Suggestion(
                category=SuggestionCategory.SOURCES,
                priority=SuggestionPriority.CRITICAL,
                title="通过率严重过低",
                description=f"当前通过率仅 {pass_rate}%，远低于正常水平",
                action="1. 检查采集源质量 2. 调整关键词策略 3. 考虑暂停低质量数据源",
                expected_impact="通过率提升至 40% 以上"
            ))
        elif pass_rate < self.PASS_RATE_MEDIUM:
            suggestions.append(Suggestion(
                category=SuggestionCategory.SOURCES,
                priority=SuggestionPriority.HIGH,
                title="通过率偏低",
                description=f"当前通过率 {pass_rate}%，有优化空间",
                action="优化采集关键词，聚焦制造业相关词汇",
                expected_impact="通过率提升 10-15%"
            ))

        # 货代比例分析
        logistics_ratio = stats["logistics_company_ratio"]
        if logistics_ratio > self.LOGISTICS_RATIO_HIGH:
            suggestions.append(Suggestion(
                category=SuggestionCategory.KEYWORDS,
                priority=SuggestionPriority.HIGH,
                title="货代公司占比过高",
                description=f"货代公司占比 {logistics_ratio}%，需要优化过滤",
                action="1. 添加更多制造企业特征词 2. 增强货代公司识别 3. 调整来源权重",
                expected_impact="货代比例降低至 30% 以下"
            ))

        # 置信度分析
        avg_confidence = stats["avg_confidence"]
        if avg_confidence < self.CONFIDENCE_LOW:
            suggestions.append(Suggestion(
                category=SuggestionCategory.AI_MODEL,
                priority=SuggestionPriority.MEDIUM,
                title="AI分析置信度偏低",
                description=f"平均置信度 {avg_confidence}，可能影响分析准确性",
                action="1. 检查AI提示词 2. 优化内容预处理 3. 考虑增加更多特征字段",
                expected_impact="置信度提升至 75 以上"
            ))

        # 关键词建议
        keyword_suggestions = await self._get_keyword_suggestions()
        suggestions.extend(keyword_suggestions)

        # 按优先级排序
        return self._prioritize(suggestions)

    async def _get_keyword_suggestions(self) -> List[Suggestion]:
        """获取关键词相关建议"""
        suggestions = []

        # 分析行业分布
        async with await self._get_session() as session:
            industry_stmt = select(
                TenderTable.ai_industry,
                func.count().label('count')
            ).where(
                TenderTable.quality_level == "A"
            ).group_by(TenderTable.ai_industry).order_by(func.count().desc())

            result = await session.execute(industry_stmt)
            industries = result.all()

            if industries:
                top_industries = [i[0] for i in industries[:3]]
                missing_key_industries = self._check_missing_industries(top_industries)

                if missing_key_industries:
                    suggestions.append(Suggestion(
                        category=SuggestionCategory.KEYWORDS,
                        priority=SuggestionPriority.MEDIUM,
                        title="行业覆盖不完整",
                        description=f"缺少以下重点行业: {', '.join(missing_key_industries)}",
                        action=f"添加 {', '.join(missing_key_industries)} 行业相关关键词",
                        expected_impact="提高行业覆盖度，发现更多机会"
                    ))

        return suggestions

    def _check_missing_industries(self, current_industries: List[str]) -> List[str]:
        """检查缺失的重点行业"""
        key_industries = ["汽车制造", "电子", "化工", "机械", "家电"]
        return [i for i in key_industries if i not in current_industries]

    async def _analyze_keywords(self) -> Dict[str, Any]:
        """分析关键词使用情况"""
        # 简化实现，返回基本分析结果
        return {
            "missing_industries": [],
            "overused_keywords": []
        }

    def _prioritize(self, suggestions: List[Suggestion]) -> List[Suggestion]:
        """按优先级排序"""
        return sorted(suggestions, key=lambda s: s.priority.order, reverse=True)

    def format_report(self, suggestions: List[Suggestion]) -> str:
        """
        格式化建议报告

        Args:
            suggestions: 建议列表

        Returns:
            格式化的报告字符串
        """
        if not suggestions:
            return "当前系统运行良好，暂无优化建议。"

        lines = ["# 系统优化建议报告", ""]
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"建议数量: {len(suggestions)}")
        lines.append("")

        for i, s in enumerate(suggestions, 1):
            priority_emoji = {
                SuggestionPriority.CRITICAL: "🔴",
                SuggestionPriority.HIGH: "🟠",
                SuggestionPriority.MEDIUM: "🟡",
                SuggestionPriority.LOW: "🟢"
            }.get(s.priority, "⚪")

            lines.append(f"## {i}. {s.title} {priority_emoji}")
            lines.append(f"- **类别**: {s.category.value}")
            lines.append(f"- **优先级**: {s.priority.value}")
            lines.append(f"- **描述**: {s.description}")
            lines.append(f"- **建议操作**: {s.action}")
            lines.append(f"- **预期影响**: {s.expected_impact}")
            lines.append("")

        return "\n".join(lines)

    async def save_suggestions(self, suggestions: List[Suggestion], filepath: str) -> None:
        """保存建议到文件"""
        import json
        import os

        data = {
            "generated_at": datetime.now().isoformat(),
            "suggestions": [s.to_dict() for s in suggestions]
        }

        # 确保目录存在
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"优化建议已保存到 {filepath}")
