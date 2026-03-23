# src/processors/analysis_pipeline.py
"""
分析流水线 - 整合AI分析和质量过滤

流程：
1. 调用AI分析器分析招标信息
2. 调用质量过滤器过滤和分级
3. 记录日志
4. 返回处理结果
"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from src.services.ai_analyzer import AIAnalyzer, TenderAnalysisResult
from src.processors.quality_filter import QualityFilter, QualityLevel

logger = logging.getLogger(__name__)


class AnalysisPipeline:
    """分析流水线"""

    def __init__(
        self,
        analyzer: Optional[AIAnalyzer] = None,
        filter_instance: Optional[QualityFilter] = None
    ):
        """
        初始化分析流水线

        Args:
            analyzer: AI分析器（可选，默认创建新的）
            filter_instance: 质量过滤器（可选，默认创建新的）
        """
        self.analyzer = analyzer or AIAnalyzer()
        self.filter = filter_instance or QualityFilter()

    async def process(self, tender: dict) -> dict:
        """
        处理单条招标

        Args:
            tender: {"title": ..., "source_url": ..., "content": ...}

        Returns:
            {
                "passed": bool,
                "level": "A"/"B"/"C",
                "analysis": TenderAnalysisResult,
                "filter_result": FilterResult,
                "reject_reasons": [...],
                "warnings": [...],
                "processed_at": datetime
            }
        """
        processed_at = datetime.now()
        title = tender.get("title", "")[:30]

        try:
            # Step 1: AI分析
            analysis = await self.analyzer.analyze(tender)

            # Step 2: 质量过滤
            filter_result = self.filter.filter(analysis)

            # Step 3: 记录日志
            if filter_result.passed:
                logger.info(
                    f"招标通过: {title} "
                    f"级别={filter_result.level.value} "
                    f"置信度={analysis.confidence}"
                )
            else:
                logger.info(
                    f"招标拒绝: {title} "
                    f"原因={filter_result.reject_reasons}"
                )

            return {
                "passed": filter_result.passed,
                "level": filter_result.level.value,
                "analysis": analysis,
                "filter_result": filter_result,
                "reject_reasons": filter_result.reject_reasons,
                "warnings": filter_result.warnings,
                "processed_at": processed_at
            }

        except Exception as e:
            logger.error(f"分析失败: {title} - {e}")
            return {
                "passed": False,
                "level": "C",
                "analysis": None,
                "filter_result": None,
                "reject_reasons": [f"分析异常: {str(e)}"],
                "warnings": [],
                "processed_at": processed_at
            }

    async def process_batch(self, tenders: List[dict]) -> Dict[str, Any]:
        """
        批量处理

        Args:
            tenders: 招标信息列表

        Returns:
            {
                "total": int,
                "passed": int,
                "rejected": int,
                "level_a": int,
                "level_b": int,
                "results": [...]
            }
        """
        results = []
        passed_count = 0
        rejected_count = 0
        level_a_count = 0
        level_b_count = 0

        for tender in tenders:
            result = await self.process(tender)
            results.append(result)

            if result["passed"]:
                passed_count += 1
                if result["level"] == "A":
                    level_a_count += 1
                else:
                    level_b_count += 1
            else:
                rejected_count += 1

        logger.info(
            f"批量处理完成: 总数={len(tenders)} "
            f"通过={passed_count}(A级={level_a_count}, B级={level_b_count}) "
            f"拒绝={rejected_count}"
        )

        return {
            "total": len(tenders),
            "passed": passed_count,
            "rejected": rejected_count,
            "level_a": level_a_count,
            "level_b": level_b_count,
            "results": results
        }

    async def process_and_store(self, tender: dict, session) -> dict:
        """
        处理并存储到数据库

        Args:
            tender: 招标信息
            session: 数据库会话

        Returns:
            处理结果（包含存储的记录ID）
        """
        from src.models.database import TenderTable

        result = await self.process(tender)

        if result["passed"] and result["analysis"]:
            analysis = result["analysis"]

            # 创建数据库记录
            db_record = TenderTable(
                title=tender.get("title", ""),
                company_name=tender.get("company_name", "未知"),
                industry=tender.get("industry", "other"),
                source_type=tender.get("source_type", "official"),
                source_url=tender.get("source_url", ""),
                publish_date=tender.get("publish_date", datetime.now()),
                deadline=analysis.deadline,
                description=tender.get("content", ""),
                # AI分析字段
                is_logistics_company=analysis.is_logistics_company,
                ai_industry=analysis.industry,
                ai_confidence=analysis.confidence,
                ai_relevance_score=analysis.relevance_score,
                quality_level=result["level"],
                ai_summary=analysis.summary,
                analyzed_at=datetime.now(),
                raw_content=tender.get("content", "")
            )

            session.add(db_record)
            await session.commit()
            await session.refresh(db_record)

            result["db_id"] = db_record.id

        return result
