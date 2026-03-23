"""
企业发现器 - 从搜索结果中自动发现新的目标企业

功能：
- 从招标信息中提取公司名称
- 判断是否为制造企业（排除物流、货代等同行）
- 自动分类行业
- 保存到 MonitorCompany 数据库表
"""
import logging
import re
from datetime import datetime
from typing import List, Dict, Optional

from sqlalchemy import select

from src.models.database import async_session_maker, MonitorCompany
from src.services.company_classifier import classify_company

logger = logging.getLogger(__name__)


class EnterpriseDiscovery:
    """企业发现器 - 自动发现制造企业"""

    # 制造业关键词
    MANUFACTURING_KEYWORDS = [
        "制造", "实业", "工业", "科技", "电子",
        "汽车", "机械", "装备", "能源", "化工",
        "材料", "医药", "食品", "纺织", "家电",
        "股份", "集团", "技术",  # 大型企业常见后缀
    ]

    # 需要排除的公司类型
    EXCLUDE_COMPANY_TYPES = [
        "物流", "货代", "货运", "快递", "供应链",
        "报关", "仓储", "运输", "船务", "航运",
        "咨询", "服务", "人力资源", "招聘",
    ]

    def __init__(self):
        """初始化企业发现器"""
        pass

    def is_manufacturing_company(self, company_name: str) -> bool:
        """判断是否为制造企业

        Args:
            company_name: 公司名称

        Returns:
            bool: 是否为制造企业
        """
        if not company_name:
            return False

        name_lower = company_name.lower()

        # 先检查排除词
        for exclude in self.EXCLUDE_COMPANY_TYPES:
            if exclude in name_lower or exclude in company_name:
                return False

        # 检查制造业关键词
        for keyword in self.MANUFACTURING_KEYWORDS:
            if keyword in company_name:
                return True

        return False

    def extract_company_info(
        self,
        title: str,
        content: str = ""
    ) -> Dict[str, Optional[str]]:
        """从标题和内容中提取公司信息

        Args:
            title: 标题
            content: 内容

        Returns:
            Dict: {"name": 公司名称, "industry": 行业}
        """
        text = f"{title} {content}"

        # 常见公司名称模式
        patterns = [
            r"([\u4e00-\u9fa5]{2,10}(?:股份|集团|有限|实业|制造|科技|工业)[\u4e00-\u9fa5]{0,10}(?:公司|集团))",
            r"([\u4e00-\u9fa5]{2,8}(?:汽车|电子|机械|能源|化工|医药)[\u4e00-\u9fa5]{0,5}(?:公司|集团)?)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                company_name = match.group(1)
                # 验证是否为制造企业
                if self.is_manufacturing_company(company_name):
                    industry = classify_company(company_name)
                    # classify_company 返回字符串
                    return {
                        "name": company_name,
                        "industry": industry if industry and industry != "未分类" else "other"
                    }

        return {"name": None, "industry": None}

    async def discover(
        self,
        keywords: Optional[List[str]] = None,
        max_companies: int = 20
    ) -> List[Dict]:
        """发现新企业

        Args:
            keywords: 搜索关键词列表
            max_companies: 最多发现企业数

        Returns:
            List[Dict]: 发现的企业列表
        """
        from src.services.smart_searcher import smart_searcher

        if keywords is None:
            keywords = ["出口", "物流招标", "国际物流", "海运招标"]

        discovered = []
        seen_names = set()

        # 获取已存在的企业名称
        existing_names = await self._get_existing_company_names()

        for keyword in keywords:
            if len(discovered) >= max_companies:
                break

            try:
                query = f"{keyword} 2026 -招聘 -货代"
                results = await smart_searcher.search(query, apply_filters=True)

                for item in results:
                    info = self.extract_company_info(
                        title=item.get("title", ""),
                        content=item.get("content", "")
                    )

                    name = info.get("name")
                    if name and name not in seen_names and name not in existing_names:
                        if self.is_manufacturing_company(name):
                            discovered.append({
                                "name": name,
                                "industry": info.get("industry", "other"),
                                "source_url": item.get("url", ""),
                                "discovered_at": datetime.now().isoformat()
                            })
                            seen_names.add(name)

            except Exception as e:
                logger.warning(f"搜索关键词 {keyword} 失败: {e}")
                continue

        return discovered[:max_companies]

    async def save_discovered_companies(self, companies: List[Dict]) -> int:
        """保存发现的企业到数据库

        Args:
            companies: 企业列表

        Returns:
            int: 保存的企业数量
        """
        if not companies:
            return 0

        saved_count = 0

        try:
            async with async_session_maker() as session:
                for company in companies:
                    # 检查是否已存在
                    stmt = select(MonitorCompany).where(
                        MonitorCompany.name == company["name"]
                    )
                    result = await session.execute(stmt)
                    if result.scalar_one_or_none():
                        continue

                    # 创建新记录
                    new_company = MonitorCompany(
                        name=company["name"],
                        industry=company.get("industry"),
                        discovery_source="search",
                        discovered_at=datetime.now(),
                        trust_level="medium"
                    )
                    session.add(new_company)
                    saved_count += 1

                await session.commit()

        except Exception as e:
            logger.error(f"保存企业失败: {e}")

        return saved_count

    async def _get_existing_company_names(self) -> set:
        """获取已存在的企业名称集合

        Returns:
            set: 企业名称集合
        """
        try:
            async with async_session_maker() as session:
                stmt = select(MonitorCompany.name)
                result = await session.execute(stmt)
                names = set(result.scalars().all())
                return names
        except Exception as e:
            logger.warning(f"获取现有企业名称失败: {e}")
            return set()


# 单例
enterprise_discovery = EnterpriseDiscovery()
