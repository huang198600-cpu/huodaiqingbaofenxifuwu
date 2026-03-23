"""
采招网 (bidcenter.com.cn) 采集器
使用 httpx + BeautifulSoup 解析页面
"""
import asyncio
import re
from typing import List, Optional
from datetime import datetime
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType


class BidCenterCollector(BaseCollector):
    """采招网采集器"""

    def __init__(self, max_pages: int = 2):
        super().__init__("采招网")
        self.max_pages = max_pages
        self.base_url = "https://www.bidcenter.com.cn"
        self.list_url = "https://www.bidcenter.com.cn/zbpage-{page}-1.html"

        # HTTP 客户端配置
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }

    async def collect(self) -> List[TenderInfo]:
        """采集招标信息"""
        tenders = []

        async with httpx.AsyncClient(timeout=30.0, headers=self.headers, follow_redirects=True) as client:
            for page in range(1, self.max_pages + 1):
                print(f"\n正在采集第 {page} 页...")

                url = self.list_url.format(page=page)
                try:
                    response = await client.get(url)
                    response.encoding = 'utf-8'

                    if response.status_code != 200:
                        print(f"  ❌ 页面请求失败: {response.status_code}")
                        continue

                    # 解析 HTML
                    soup = BeautifulSoup(response.text, 'lxml')

                    # 查找招标信息表格
                    # 根据页面结构，招标信息在 tbody 标签下的 tr 中
                    tbody = soup.find('tbody')
                    if not tbody:
                        # 尝试其他可能的 selector
                        tbody = soup.find('table', class_=re.compile('list|tender'))

                    if tbody:
                        rows = tbody.find_all('tr')
                        print(f"  找到 {len(rows)} 条数据")
                    else:
                        # 尝试直接查找所有 tr
                        rows = soup.find_all('tr')
                        print(f"  找到 {len(rows)} 个 tr 元素")

                    for row in rows:
                        try:
                            tender = self._parse_row(row, soup)
                            if tender and self.validate_tender(tender):
                                tenders.append(tender)
                                print(f"  ✓ {tender.title[:50]}...")
                        except Exception as e:
                            continue

                except Exception as e:
                    print(f"  ❌ 采集第 {page} 页失败: {e}")
                    continue

        print(f"\n共采集到 {len(tenders)} 条招标信息")
        return tenders

    def _parse_row(self, row, soup) -> Optional[TenderInfo]:
        """解析单行数据"""
        # 获取所有单元格
        cells = row.find_all('td')
        if len(cells) < 4:
            return None

        try:
            # 提取数据（根据页面结构调整索引）
            # 通常顺序：类型 | 标题(链接) | 时间 | 地区
            tender_type = cells[0].get_text(strip=True) if len(cells) > 0 else ""

            # 标题和链接
            title_cell = cells[1] if len(cells) > 1 else None
            if not title_cell:
                return None

            title_link = title_cell.find('a')
            if not title_link:
                return None

            title = title_link.get_text(strip=True)
            href = title_link.get('href', '')

            # 确保是完整URL
            if href and not href.startswith('http'):
                href = urljoin(self.base_url, href)

            # 发布时间
            time_str = cells[2].get_text(strip=True) if len(cells) > 2 else ""
            publish_date = self._parse_date(time_str)

            # 地区
            location = cells[3].get_text(strip=True) if len(cells) > 3 else ""

            # 解析公司名称
            company_name = self._extract_company_name(title, location)

            # 分类行业
            industry = self._classify_industry(title)

            # 创建对象
            tender = TenderInfo(
                title=title,
                company_name=company_name,
                industry=industry,
                source_type=SourceType.BIDCENTER,
                source_url=href,
                publish_date=publish_date,
                description=f"类型：{tender_type}，地区：{location}",
                contact_info="详见原链接"
            )

            return tender

        except Exception as e:
            return None

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串"""
        if not date_str:
            return datetime.now()

        # 尝试多种日期格式
        formats = [
            "%Y/%m/%d",
            "%Y-%m-%d",
            "%Y/%m/%d %H:%M",
            "%Y-%m-%d %H:%M",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except:
                continue

        return datetime.now()

    def _extract_company_name(self, title: str, location: str) -> str:
        """从标题中提取公司名称"""
        # 常见的公司名称后缀
        company_suffixes = [
            "有限公司", "股份有限公司", "集团", "公司",
            "有限公司", "股份公司", "集团", "Co.", "Ltd."
        ]

        # 尝试从标题中提取
        for suffix in company_suffixes:
            if suffix in title:
                idx = title.index(suffix)
                # 向前查找公司名称的开始
                start = max(0, idx - 20)
                company = title[start:idx + len(suffix)]
                # 清理
                company = re.sub(r'^[^a-zA-Z\u4e00-\u9fa5]+', '', company)
                if len(company) > 3:
                    return company.strip()

        # 如果提取失败，返回地区+默认名称
        return f"{location}招标单位" if location else "招标单位"

    def _classify_industry(self, title: str) -> IndustryType:
        """根据标题分类行业"""
        title_lower = title.lower()

        # 物流相关关键词
        if any(kw in title_lower for kw in [
            "物流", "运输", "货运", "仓储", "配送",
            "航运", "海运", "空运", "铁路", "快递",
            "logistics", "shipping", "transport"
        ]):
            return IndustryType.LOGISTICS

        # 工程建设
        if any(kw in title_lower for kw in [
            "工程", "建筑", "施工", "建设", "装修",
            "市政", "公路", "桥梁", "隧道", "监理"
        ]):
            return IndustryType.CONSTRUCTION

        # 机械设备
        if any(kw in title_lower for kw in [
            "设备", "机械", "仪器", "机器", "装备", "服务器"
        ]):
            return IndustryType.MANUFACTURING

        # 医疗
        if any(kw in title_lower for kw in [
            "医疗", "医院", "药品", "器械", "保健", "卫生"
        ]):
            return IndustryType.HEALTHCARE

        # 能源
        if any(kw in title_lower for kw in [
            "电力", "能源", "石油", "天然气", "新能源",
            "光伏", "风电", "水电", "变电站"
        ]):
            return IndustryType.ENERGY

        # IT/科技
        if any(kw in title_lower for kw in [
            "软件", "系统", "网络", "信息化", "智能",
            "数据", "计算机", "平台", "数字化"
        ]):
            return IndustryType.IT

        # 默认为其他
        return IndustryType.OTHER


async def main():
    """测试采集器"""
    collector = BidCenterCollector(max_pages=1)
    tenders = await collector.collect()

    print(f"\n=== 采集结果 ===")
    for i, tender in enumerate(tenders[:5], 1):
        print(f"\n{i}. {tender.title}")
        print(f"   公司: {tender.company_name}")
        print(f"   行业: {tender.industry.value}")
        print(f"   时间: {tender.publish_date}")
        print(f"   链接: {tender.source_url}")


if __name__ == "__main__":
    asyncio.run(main())
