#!/usr/bin/env python3
"""
真实招标数据采集器
遵循 robot.txt 规范，合理设置请求间隔
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import httpx
from datetime import datetime
from bs4 import BeautifulSoup
from urllib import robotparser
from urllib.parse import urljoin, urlparse
import time
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


class RobotsTxtCache:
    """robot.txt 解析缓存"""
    def __init__(self):
        self.cache = {}

    def can_fetch(self, url, user_agent='*'):
        """检查是否允许爬取"""
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        if base_url not in self.cache:
            # 获取 robot.txt
            robots_url = f"{base_url}/robots.txt"
            rp = robotparser.RobotFileParser()
            rp.set_url(robots_url)
            try:
                rp.read()
            except:
                # 如果无法获取 robot.txt，假设允许爬取
                rp = None
            self.cache[base_url] = rp

        rp = self.cache[base_url]
        if rp is None:
            return True

        return rp.can_fetch(user_agent, url)


class TenderCollector:
    """招标数据采集器基类"""

    def __init__(self, base_url, name="Unknown"):
        self.base_url = base_url
        self.name = name
        self.robots_cache = RobotsTxtCache()
        self.last_request_time = 0
        self.min_request_interval = 2  # 最小请求间隔2秒

    async def fetch_page(self, url, headers=None):
        """获取页面内容"""
        # 检查 robot.txt
        if not self.robots_cache.can_fetch(url):
            print(f"⚠️  robot.txt 禁止访问: {url}")
            return None

        # 限流：确保请求间隔
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        if elapsed < self.min_request_interval:
            await asyncio.sleep(self.min_request_interval - elapsed)

        # 设置默认 headers
        default_headers = {
            'User-Agent': 'Mozilla/5.0 (compatible; TenderBot/1.0; +https://github.com/tender-bot)',
        }
        if headers:
            default_headers.update(headers)

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=default_headers, follow_redirects=True)
                self.last_request_time = time.time()

                if response.status_code == 200:
                    return response.text
                else:
                    print(f"⚠️  HTTP {response.status_code}: {url}")
                    return None

        except Exception as e:
            print(f"❌ 请求失败 {url}: {e}")
            return None

    def parse_tender_info(self, html, url):
        """解析招标信息，子类需要实现"""
        raise NotImplementedError

    async def collect(self):
        """采集招标信息"""
        raise NotImplementedError


class GovernmentTenderCollector(TenderCollector):
    """政府采购网站采集器示例"""

    def __init__(self):
        # 使用公开的政府采购网站
        super().__init__(
            base_url="http://www.ccgp.gov.cn",
            name="政府采购网"
        )

    async def collect_logistics_tenders(self, limit=20):
        """采集物流相关招标"""
        print(f"\n{'='*70}")
        print(f"采集: {self.name}")
        print(f"{'='*70}")

        tenders = []

        # 构建搜索URL - 物流服务相关
        search_url = f"{self.base_url}/searchpage?keyword=%E7%89%A9%E6%B5%81"

        html = await self.fetch_page(search_url)
        if not html:
            print(f"❌ 无法获取页面: {search_url}")
            return tenders

        # 解析页面
        soup = BeautifulSoup(html, 'html.parser')

        # 查找招标信息列表
        items = soup.find_all('li', class_='vT-srch-result-list-bid')[:limit]

        for item in items:
            try:
                # 提取标题
                title_elem = item.find('a')
                if not title_elem:
                    continue
                title = title_elem.get_text(strip=True)

                # 提取链接
                detail_url = title_elem.get('href', '')
                if detail_url and not detail_url.startswith('http'):
                    detail_url = urljoin(self.base_url, detail_url)

                # 提取发布日期
                date_elem = item.find('span', class_='vT-srch-result-list-bid-time')
                publish_date_str = date_elem.get_text(strip=True) if date_elem else ''
                publish_date = self.parse_date(publish_date_str)

                # 提取其他信息（需要访问详情页）
                detail_html = await self.fetch_page(detail_url)
                if detail_html:
                    tender_info = self.parse_detail_page(detail_html, title, detail_url, publish_date)
                    if tender_info:
                        tenders.append(tender_info)
                        print(f"✓ 采集: {title[:50]}...")

                # 限制数量
                if len(tenders) >= limit:
                    break

            except Exception as e:
                print(f"⚠️  解析失败: {e}")
                continue

        print(f"\n✅ 共采集 {len(tenders)} 条招标信息")
        return tenders

    def parse_detail_page(self, html, title, url, publish_date):
        """解析详情页"""
        soup = BeautifulSoup(html, 'html.parser')

        # 提取内容
        content_div = soup.find('div', class_='vF_de_detail_main')
        if not content_div:
            return None

        content = content_div.get_text(separator='\n', strip=True)

        # 尝试提取关键信息
        company_name = self.extract_company(content)
        deadline = self.extract_deadline(content)
        contact_info = self.extract_contact(content)
        description = content[:200] + '...' if len(content) > 200 else content

        # 判断行业
        industry = self.classify_industry(title + content)

        return {
            "title": f"【招标】{title}",
            "company_name": company_name,
            "industry": industry,
            "source_type": "government",
            "source_url": url,
            "publish_date": publish_date or datetime.now(),
            "deadline": deadline,
            "description": description,
            "contact_info": contact_info
        }

    def parse_date(self, date_str):
        """解析日期字符串"""
        try:
            # 处理各种日期格式
            formats = ['%Y-%m-%d', '%Y年%m月%d日', '%Y/%m/%d']
            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except:
                    continue
        except:
            pass
        return datetime.now()

    def extract_company(self, content):
        """从内容中提取公司名称"""
        # 简单的实现，查找"采购人"、"招标人"等关键词
        import re
        patterns = [
            r'采购人[：:]\s*([^\n]+)',
            r'招标人[：:]\s*([^\n]+)',
            r'采购单位[：:]\s*([^\n]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                return match.group(1).strip()
        return "政府采购单位"

    def extract_deadline(self, content):
        """提取截止日期"""
        import re
        patterns = [
            r'截止时间[：:]\s*(\d{4}[-年]\d{1,2}[-月]\d{1,2})',
            r'投标截止时间[：:]\s*(\d{4}[-年]\d{1,2}[-月]\d{1,2})',
            r'开标时间[：:]\s*(\d{4}[-年]\d{1,2}[-月]\d{1,2})',
        ]
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                date_str = match.group(1)
                return self.parse_date(date_str)
        return None

    def extract_contact(self, content):
        """提取联系方式"""
        import re
        # 查找电话号码
        phone_match = re.search(r'0?\d{2,3}-?\d{7,8}|1\d{10}', content)
        if phone_match:
            return f"联系人: {phone_match.group()}"
        return "详见招标文件"

    def classify_industry(self, text):
        """根据文本分类行业"""
        keywords = {
            'logistics': ['物流', '运输', '货运', '仓储', '配送'],
            'manufacturing': ['制造', '生产', '加工', '设备'],
            'construction': ['建筑', '工程', '施工', '建设'],
            'automotive': ['汽车', '车辆'],
            'healthcare': ['医疗', '医院', '药品'],
            'energy': ['能源', '电力', '石油'],
            'other': ['采购', '服务']
        }

        text_lower = text.lower()
        for industry, words in keywords.items():
            if any(word in text for word in words):
                return industry

        return 'other'


async def save_tenders(tenders):
    """保存招标数据到数据库"""
    if not tenders:
        print("没有数据需要保存")
        return 0

    print(f"\n{'='*70}")
    print("保存数据到数据库")
    print(f"{'='*70}")

    saved_count = 0

    async with AsyncSessionLocal() as session:
        # 检查重复
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        for tender_data in tenders:
            # 去重
            if tender_data["source_url"] in existing_urls:
                print(f"⊘ 跳过重复: {tender_data['title'][:50]}...")
                continue

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                saved_count += 1
                print(f"✓ 保存: {tender_data['title'][:50]}...")

            except Exception as e:
                print(f"✗ 保存失败: {e}")

        await session.commit()

    print(f"\n✅ 成功保存 {saved_count} 条数据")
    return saved_count


async def show_statistics():
    """显示数据统计"""
    from sqlalchemy import func

    async with AsyncSessionLocal() as session:
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        print(f"\n{'='*70}")
        print(f"数据库统计: 共 {total} 条招标信息")
        print(f"{'='*70}")


async def main():
    """主函数"""
    print("\n" + "="*70)
    print("真实招标数据采集器")
    print("="*70)
    print("\n遵循规范:")
    print("  ✓ 检查 robot.txt")
    print("  ✓ 设置请求间隔（2秒）")
    print("  ✓ 使用 User-Agent 标识")
    print("  ✓ 只采集物流相关招标")

    # 创建采集器
    collector = GovernmentTenderCollector()

    # 采集数据
    tenders = await collector.collect_logistics_tenders(limit=10)

    # 保存数据
    if tenders:
        count = await save_tenders(tenders)
        if count > 0:
            await show_statistics()

    print("\n" + "="*70)
    print("采集完成")
    print("="*70)


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
