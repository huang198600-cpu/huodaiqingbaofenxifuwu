# src/services/enterprise_discovery_service.py
"""
企业发现服务 - 使用GLM发现和生成企业名单

主要功能：
1. 按行业发现出口企业
2. 生成企业名单
3. 解析和验证企业信息
4. 去重和规范化

核心原则：
- 数据来源可追溯
- 不编造企业信息
"""

import os
import re
import logging
from typing import List, Dict, Any, Optional
import httpx
from datetime import datetime

from src.models.enterprise import Enterprise, EnterprisePriority

logger = logging.getLogger(__name__)

# 配置
GLM_API_KEY = os.getenv("GLM_API_KEY", "")
GLM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
GLM_MODEL = "glm-5"


class EnterpriseDiscoveryService:
    """企业发现服务"""

    # 行业列表
    INDUSTRIES = [
        "汽车制造", "电子产品", "化工", "纺织服装",
        "机械设备", "家电", "医药", "食品加工",
        "建材", "新能源"
    ]

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or GLM_API_KEY

    async def discover_by_industry(
        self,
        industry: str,
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        按行业发现企业

        Args:
            industry: 行业名称
            count: 需要发现的企业数量

        Returns:
            企业信息列表
        """
        prompt = self._build_industry_prompt(industry, count)
        response = await self._call_glm(prompt)
        enterprises = self._parse_enterprise_list(response)

        # 去重
        enterprises = self._deduplicate(enterprises)

        logger.info(f"从行业 {industry} 发现 {len(enterprises)} 家企业")
        return enterprises

    async def discover_export_companies(
        self,
        count: int = 50
    ) -> List[Dict[str, Any]]:
        """
        发现出口企业（跨行业）

        Args:
            count: 需要发现的企业数量

        Returns:
            企业信息列表
        """
        prompt = self._build_export_prompt(count)
        response = await self._call_glm(prompt)
        enterprises = self._parse_enterprise_list(response)

        # 去重
        enterprises = self._deduplicate(enterprises)

        logger.info(f"发现 {len(enterprises)} 家出口企业")
        return enterprises

    async def discover_all_industries(
        self,
        count_per_industry: int = 10
    ) -> List[Dict[str, Any]]:
        """
        发现所有行业的企业

        Args:
            count_per_industry: 每个行业的企业数量

        Returns:
            企业信息列表
        """
        all_enterprises = []

        for industry in self.INDUSTRIES:
            try:
                enterprises = await self.discover_by_industry(
                    industry,
                    count=count_per_industry
                )
                all_enterprises.extend(enterprises)
            except Exception as e:
                logger.error(f"发现 {industry} 企业失败: {e}")

        # 最终去重
        all_enterprises = self._deduplicate(all_enterprises)

        logger.info(f"从所有行业发现 {len(all_enterprises)} 家企业")
        return all_enterprises

    def _build_industry_prompt(self, industry: str, count: int) -> str:
        """构建行业发现Prompt"""
        return f"""请列出中国{industry}行业的{count}家主要出口企业。

要求：
1. 只列出有出口业务的企业
2. 每行一个企业，格式：企业名称 - 行业 - 官网URL
3. 不要列出物流公司、货代公司
4. 优先列出大型制造企业

示例格式：
1. 比亚迪股份有限公司 - 汽车制造 - https://www.byd.com
2. 吉利汽车集团 - 汽车制造 - https://www.geely.com

请开始列出企业：
"""

    def _build_export_prompt(self, count: int) -> str:
        """构建出口企业发现Prompt"""
        return f"""请列出中国出口额最大的{count}家制造业企业。

要求：
1. 只列出制造业企业，不要列出贸易公司、物流公司
2. 每行一个企业，格式：企业名称 - 行业 - 官网URL
3. 按出口额从大到小排列
4. 涵盖汽车、电子、化工、纺织、机械、家电、医药等行业

示例格式：
1. 华为技术有限公司 - 电子产品 - https://www.huawei.com
2. 比亚迪股份有限公司 - 汽车制造 - https://www.byd.com

请开始列出企业：
"""

    async def _call_glm(self, prompt: str) -> str:
        """调用GLM API"""
        if not self.api_key:
            raise ValueError("GLM_API_KEY 未配置")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": GLM_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "temperature": 0.7,
            "max_tokens": 4000
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(GLM_API_URL, headers=headers, json=payload)

            if response.status_code != 200:
                raise Exception(f"GLM API error: {response.status_code}")

            result = response.json()
            return result["choices"][0]["message"]["content"]

    def _parse_enterprise_list(self, response: str) -> List[Dict[str, Any]]:
        """解析GLM返回的企业列表"""
        enterprises = []
        lines = response.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            enterprise = self._parse_single_line(line)
            if enterprise and self._validate_enterprise(enterprise):
                enterprises.append(enterprise)

        return enterprises

    def _parse_single_line(self, line: str) -> Optional[Dict[str, Any]]:
        """解析单行企业信息"""
        # 清理行号
        line = re.sub(r'^\d+[\.\、\)]\s*', '', line)
        line = re.sub(r'^[-\*]\s*', '', line)

        # 尝试多种分隔符
        separators = [' - ', ' – ', ' — ', '｜', '|', '，', ',']

        parts = None
        for sep in separators:
            if sep in line:
                parts = [p.strip() for p in line.split(sep)]
                break

        if not parts or len(parts) < 2:
            # 尝试提取URL
            url_match = re.search(r'https?://[^\s]+', line)
            name = re.sub(r'https?://[^\s]+', '', line).strip()
            name = re.sub(r'[-–—|｜，,].*$', '', name).strip()

            if name:
                return {
                    "name": self._clean_name(name),
                    "industry": "未知",
                    "website": url_match.group(0) if url_match else None
                }
            return None

        # 解析各部分
        name = self._clean_name(parts[0])
        industry = parts[1] if len(parts) > 1 else "未知"

        # 提取URL
        website = None
        for part in parts[2:] if len(parts) > 2 else []:
            url_match = re.search(r'https?://[^\s]+', part)
            if url_match:
                website = url_match.group(0)
                break

        return {
            "name": name,
            "industry": industry,
            "website": self._normalize_url(website) if website else None
        }

    def _validate_enterprise(self, enterprise: Dict[str, Any]) -> bool:
        """验证企业信息"""
        if not enterprise.get("name"):
            return False

        name = enterprise["name"]

        # 过滤掉非企业
        exclude_keywords = [
            "物流公司", "货代", "船公司", "快递",
            "银行", "保险", "证券", "投资",
            "大学", "学院", "研究所", "研究院"
        ]

        for keyword in exclude_keywords:
            if keyword in name:
                return False

        return True

    def _clean_name(self, name: str) -> str:
        """清理企业名称"""
        # 移除行号
        name = re.sub(r'^\d+[\.\、\)]\s*', '', name)
        # 移除前缀符号
        name = re.sub(r'^[-\*\•]\s*', '', name)
        # 移除多余空格
        name = ' '.join(name.split())
        return name.strip()

    def _normalize_url(self, url: Optional[str]) -> Optional[str]:
        """规范化URL"""
        if not url:
            return None

        url = url.strip()

        # 移除末尾的标点
        url = re.sub(r'[。，,；;]+$', '', url)

        # 添加协议
        if not url.startswith('http://') and not url.startswith('https://'):
            url = 'https://' + url

        return url

    def _deduplicate(self, enterprises: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重"""
        seen_names = set()
        seen_websites = set()
        unique = []

        for e in enterprises:
            name = e.get("name", "")
            website = e.get("website", "")

            # 简化名称用于比较
            simple_name = re.sub(r'(股份)?有限公司|(集团)?公司|集团', '', name)

            # 检查是否重复
            is_duplicate = False
            for seen in seen_names:
                if simple_name in seen or seen in simple_name:
                    is_duplicate = True
                    break

            if website and website in seen_websites:
                is_duplicate = True

            if not is_duplicate:
                seen_names.add(simple_name)
                if website:
                    seen_websites.add(website)
                unique.append(e)

        return unique

    def to_enterprise_models(
        self,
        enterprises: List[Dict[str, Any]],
        priority: EnterprisePriority = EnterprisePriority.C
    ) -> List[Enterprise]:
        """转换为Enterprise模型"""
        models = []

        for e in enterprises:
            try:
                model = Enterprise(
                    name=e["name"],
                    industry=e.get("industry"),
                    official_website=e.get("website"),
                    is_export_enterprise=True,
                    priority=priority,
                    discovery_source="glm_generated",
                    discovered_at=datetime.now()
                )
                models.append(model)
            except Exception as ex:
                logger.warning(f"转换企业模型失败: {e.get('name')} - {ex}")

        return models
