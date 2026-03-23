"""
企业定向监控系统

专门监控有出口需求的大型制造企业，及时发现物流/货运相关招标信息

目标客户类型：
- 汽车制造（整车出口需要海运）
- 新能源/光伏（海外市场扩张）
- 大型装备制造（需要物流服务）
- 电子/家电（出口需求大）
"""
import asyncio
import json
import logging
from typing import List, Dict, Optional, Set
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from hashlib import md5

from src.collectors.enterprise_official import EnterpriseConfig, EnterpriseOfficialCollector
from src.processors.logistics_filter import LogisticsKeywordFilter
from src.models.tender import TenderInfo, IndustryType

logger = logging.getLogger(__name__)


# 货代公司的目标客户配置
# 使用内置的TARGET_ENTERPRISES，从src.collectors.enterprise_official导入
from src.collectors.enterprise_official import TARGET_ENTERPRISES as TARGET_CUSTOMERS

# 企业描述信息（用于显示）
from src.collectors.customer_descriptions import CUSTOMER_DESCRIPTIONS


@dataclass
class MonitorResult:
    """监控结果"""
    enterprise_name: str
    total_tenders: int
    logistics_tenders: int
    new_tenders: List[TenderInfo] = field(default_factory=list)
    last_check: datetime = None
    status: str = "success"  # success, failed, skipped


@dataclass
class TenderRecord:
    """招标信息记录（用于去重）"""
    url: str
    title: str
    first_seen: datetime
    last_seen: datetime
    is_logistics: bool = False


class EnterpriseMonitor:
    """
    企业定向监控系统

    功能：
    - 定时监控目标企业的招标板块
    - 自动过滤物流相关招标
    - 增量更新，只推送新信息
    - 支持历史记录和去重
    """

    def __init__(
        self,
        enterprises: Optional[List[EnterpriseConfig]] = None,
        data_dir: str = "data/monitor"
    ):
        """
        初始化监控系统

        Args:
            enterprises: 要监控的企业列表（默认使用TARGET_CUSTOMERS）
            data_dir: 数据存储目录
        """
        self.enterprises = enterprises or TARGET_CUSTOMERS
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 历史记录文件
        self.history_file = self.data_dir / "tender_history.json"
        self.tender_records: Dict[str, TenderRecord] = {}

        # 加载历史记录
        self._load_history()

    def _load_history(self):
        """加载历史记录"""
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for url, record in data.items():
                        self.tender_records[url] = TenderRecord(
                            url=record['url'],
                            title=record['title'],
                            first_seen=datetime.fromisoformat(record['first_seen']),
                            last_seen=datetime.fromisoformat(record['last_seen']),
                            is_logistics=record.get('is_logistics', False)
                        )
                logger.info(f"加载历史记录: {len(self.tender_records)} 条")
            except Exception as e:
                logger.error(f"加载历史记录失败: {e}")

    def _save_history(self):
        """保存历史记录"""
        try:
            data = {}
            for url, record in self.tender_records.items():
                data[url] = {
                    'url': record.url,
                    'title': record.title,
                    'first_seen': record.first_seen.isoformat(),
                    'last_seen': record.last_seen.isoformat(),
                    'is_logistics': record.is_logistics
                }

            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"保存历史记录: {len(data)} 条")
        except Exception as e:
            logger.error(f"保存历史记录失败: {e}")

    def _is_new_tender(self, tender: TenderInfo) -> bool:
        """判断是否为新招标"""
        record = self.tender_records.get(tender.source_url)

        if record is None:
            # 新发现的招标
            self.tender_records[tender.source_url] = TenderRecord(
                url=tender.source_url,
                title=tender.title,
                first_seen=datetime.now(),
                last_seen=datetime.now()
            )
            return True

        # 更新最后看到时间
        record.last_seen = datetime.now()
        return False

    def _get_tender_age(self, tender: TenderInfo) -> timedelta:
        """获取招标信息的年龄"""
        record = self.tender_records.get(tender.source_url)
        if record:
            return datetime.now() - record.first_seen
        return timedelta()

    async def monitor_enterprise(
        self,
        enterprise: EnterpriseConfig,
        max_pages: int = 3
    ) -> MonitorResult:
        """
        监控单个企业

        Args:
            enterprise: 企业配置
            max_pages: 最大页面数

        Returns:
            MonitorResult: 监控结果
        """
        from src.collectors.enterprise_monitor import CUSTOMER_DESCRIPTIONS

        print(f"\n{'='*60}")
        print(f"🏢 监控企业: {enterprise.name}")
        print(f"   行业: {enterprise.industry.value}")

        description = CUSTOMER_DESCRIPTIONS.get(enterprise.name, "")
        if description:
            print(f"   说明: {description}")

        print(f"   官网: {enterprise.base_url}")
        print(f"{'='*60}")

        try:
            # 采集招标信息
            collector = EnterpriseOfficialCollector(
                enterprises=[enterprise],
                delay_seconds=2.0,
                max_pages_per_site=max_pages
            )

            all_tenders = await collector.collect()

            # 过滤物流相关的
            logistics_tenders = []
            new_logistics_tenders = []

            for tender in all_tenders:
                # 判断是否物流相关
                matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)

                if matches:
                    tender_is_new = self._is_new_tender(tender)

                    # 更新记录
                    self.tender_records[tender.source_url].is_logistics = True

                    logistics_tenders.append(tender)

                    if tender_is_new:
                        new_logistics_tenders.append(tender)
                        print(f"   ✨ 新发现: {tender.title[:60]}...")
                        print(f"      关键词: {keywords}")

            # 保存历史记录
            self._save_history()

            result = MonitorResult(
                enterprise_name=enterprise.name,
                total_tenders=len(all_tenders),
                logistics_tenders=len(logistics_tenders),
                new_tenders=new_logistics_tenders,
                last_check=datetime.now(),
                status="success"
            )

            # 输出统计
            print(f"\n   📊 本次检查:")
            print(f"      总招标数: {len(all_tenders)}")
            print(f"      物流相关: {len(logistics_tenders)}")
            print(f"      新发现: {len(new_logistics_tenders)}")

            return result

        except Exception as e:
            logger.error(f"监控 {enterprise.name} 失败: {e}")
            return MonitorResult(
                enterprise_name=enterprise.name,
                total_tenders=0,
                logistics_tenders=0,
                last_check=datetime.now(),
                status="failed"
            )

    async def monitor_all(
        self,
        max_pages: int = 3,
        only_logistics: bool = True
    ) -> List[MonitorResult]:
        """
        监控所有企业

        Args:
            max_pages: 每个企业最大页面数
            only_logistics: 只显示有物流招标的企业

        Returns:
            List[MonitorResult]: 所有监控结果
        """
        print("=" * 70)
        print("🔍 企业定向监控系统")
        print("=" * 70)
        print(f"监控企业数: {len(self.enterprises)}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)

        results = []

        for enterprise in self.enterprises:
            result = await self.monitor_enterprise(enterprise, max_pages)
            results.append(result)

        # 汇总报告
        self._print_summary(results, only_logistics)

        return results

    def _print_summary(self, results: List[MonitorResult], only_logistics: bool = True):
        """打印汇总报告"""
        print("\n" + "=" * 70)
        print("【监控汇总】")
        print("=" * 70)

        total_enterprises = len(results)
        successful = sum(1 for r in results if r.status == "success")
        total_tenders = sum(r.total_tenders for r in results)
        total_logistics = sum(r.logistics_tenders for r in results)
        new_tenders_count = sum(len(r.new_tenders) for r in results)

        print(f"\n监控企业: {total_enterprises}")
        print(f"成功检查: {successful}")
        print(f"总招标数: {total_tenders}")
        print(f"物流相关: {total_logistics}")
        print(f"新发现: {new_tenders_count}")

        # 有物流招标的企业
        logistics_results = [r for r in results if r.logistics_tenders > 0]

        if logistics_results:
            print(f"\n📦 有物流招标的企业 ({len(logistics_results)} 家):")
            print("-" * 70)

            for result in sorted(logistics_results, key=lambda x: x.logistics_tenders, reverse=True):
                status_icon = "🆕" if result.new_tenders else "📋"
                print(f"\n{status_icon} {result.enterprise_name}")
                print(f"   物流招标: {result.logistics_tenders} 条")
                if result.new_tenders:
                    print(f"   ✨ 新发现: {len(result.new_tenders)} 条")
                    for tender in result.new_tenders:
                        print(f"      - {tender.title[:60]}...")
                        print(f"        {tender.source_url}")
        else:
            print("\n⚠️ 本次检查未发现物流相关招标信息")
            print("💡 建议:")
            print("   1. 部分企业招标信息需要登录才能查看")
            print("   2. 可以关注企业的SRM供应商系统")
            print("   3. 建议注册为目标企业的潜在供应商")

        # 新发现的汇总
        all_new_tenders = []
        for result in results:
            all_new_tenders.extend(result.new_tenders)

        if all_new_tenders:
            print("\n" + "=" * 70)
            print("【新发现的物流招标】")
            print("=" * 70)

            for i, tender in enumerate(all_new_tenders, 1):
                matches, keywords = LogisticsKeywordFilter.matches_logistics(tender)
                print(f"\n{i}. {tender.title}")
                print(f"   公司: {tender.company_name}")
                print(f"   关键词: {keywords}")
                print(f"   时间: {tender.publish_date}")
                print(f"   链接: {tender.source_url}")

        print("\n" + "=" * 70)
        print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)


# 便捷函数
async def monitor_target_customers() -> List[MonitorResult]:
    """
    监控所有目标客户

    Returns:
        List[MonitorResult]: 监控结果
    """
    monitor = EnterpriseMonitor()
    return await monitor.monitor_all()


async def quick_monitor() -> List[TenderInfo]:
    """
    快速监控（只返回新发现的物流招标）

    Returns:
        List[TenderInfo]: 新发现的物流招标信息
    """
    monitor = EnterpriseMonitor()
    results = await monitor.monitor_all()

    new_tenders = []
    for result in results:
        new_tenders.extend(result.new_tenders)

    return new_tenders
