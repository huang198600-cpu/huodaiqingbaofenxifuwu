# src/services/ai_analyzer.py
"""
AI分析服务 - 使用智谱GLM5分析招标信息

核心功能：
1. 同行识别 - 判断是否为货代/物流公司
2. 行业分类 - 归类到具体行业
3. 字段提取 - 提取联系方式、截止日期
4. 相关性打分 - 判断国际物流招标相关性
5. 置信度 - 返回分析置信度

核心原则：不造数据，宁缺毋滥
"""

import os
import json
import logging
from typing import Optional
from pydantic import BaseModel
import httpx
from datetime import datetime

logger = logging.getLogger(__name__)

# 配置
GLM_API_KEY = os.getenv("GLM_API_KEY", "")
GLM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
GLM_MODEL = "glm-5"


class ContactInfo(BaseModel):
    """联系方式"""
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None


class TenderAnalysisResult(BaseModel):
    """招标分析结果"""
    is_logistics_company: bool
    industry: str
    contact: Optional[ContactInfo] = None
    deadline: Optional[datetime] = None
    relevance_score: int
    confidence: int
    summary: str
    raw_response: Optional[str] = None


ANALYSIS_PROMPT = """你是一个招标信息分析专家。请分析以下招标信息，返回JSON格式结果。

【招标信息】
标题：{title}
来源网址：{source_url}
内容：{content}

【分析要求】
1. is_logistics_company: 是否为货代/物流公司 (true/false)
2. industry: 行业分类 (汽车制造/电子/化工/纺织/机械/家电/医药/其他/未知)
3. contact: 联系方式 {{name, phone, email}}，找不到返回null
4. deadline: 投标截止日期 (YYYY-MM-DD)，不清楚返回null
5. relevance_score: 国际物流招标相关性 (0-100)，只有明确是国际物流相关才给高分
6. confidence: 分析置信度 (0-100)，不确定时设为低值
7. summary: 一句话摘要(20字以内)

【重要规则】
- 找不到的字段必须返回null，禁止编造或猜测
- 不确定时confidence设为低值(低于70)
- 只有明确是国际物流相关的才给高分(高于60)
- 货代公司、物流公司自招的标，is_logistics_company必须为true

【返回格式】(纯JSON，不要markdown代码块)
{{"is_logistics_company": false, "industry": "汽车制造", "contact": {{"name": "张三", "phone": "138xxxx", "email": "xxx@xxx.com"}}, "deadline": "2026-04-15", "relevance_score": 85, "confidence": 90, "summary": "比亚迪寻找海运物流服务商"}}
"""


class AIAnalyzer:
    """AI分析器"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or GLM_API_KEY
        if not self.api_key:
            raise ValueError("GLM_API_KEY 未配置")

    async def analyze(self, tender_data: dict) -> TenderAnalysisResult:
        """
        分析招标信息

        Args:
            tender_data: {"title": ..., "source_url": ..., "content": ...}

        Returns:
            TenderAnalysisResult
        """
        prompt = ANALYSIS_PROMPT.format(
            title=tender_data.get("title", ""),
            source_url=tender_data.get("source_url", ""),
            content=tender_data.get("content", "")
        )

        # 调用GLM API
        response_text = await self._call_glm(prompt)

        # 解析结果
        result = self._parse_response(response_text)

        return result

    async def _call_glm(self, prompt: str) -> str:
        """调用GLM API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": GLM_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "temperature": 0.3,  # 低温度，更确定性的输出
            "max_tokens": 1000
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(GLM_API_URL, headers=headers, json=payload)

            if response.status_code != 200:
                error_msg = f"GLM API error: {response.status_code}"
                logger.error(f"{error_msg} - {response.text[:200]}")
                raise Exception(f"{error_msg} - {response.text[:200]}")

            result = response.json()
            return result["choices"][0]["message"]["content"]

    def _parse_response(self, response_text: str) -> TenderAnalysisResult:
        """解析AI响应"""
        # 尝试提取JSON
        try:
            # 清理可能的markdown代码块
            cleaned = response_text.strip()
            if cleaned.startswith("```"):
                # 移除代码块标记
                lines = cleaned.split("\n")
                # 移除第一行（```json 或 ```）和最后一行（```）
                content_lines = []
                for i, line in enumerate(lines):
                    if i == 0 and line.startswith("```"):
                        continue
                    if line.strip() == "```":
                        continue
                    content_lines.append(line)
                cleaned = "\n".join(content_lines)

            data = json.loads(cleaned)

            # 解析联系方式
            contact = None
            if data.get("contact"):
                contact = ContactInfo(
                    name=data["contact"].get("name"),
                    phone=data["contact"].get("phone"),
                    email=data["contact"].get("email")
                )

            # 解析截止日期
            deadline = None
            if data.get("deadline"):
                try:
                    deadline = datetime.strptime(data["deadline"], "%Y-%m-%d")
                except (ValueError, TypeError):
                    pass

            return TenderAnalysisResult(
                is_logistics_company=data.get("is_logistics_company", False),
                industry=data.get("industry", "未知"),
                contact=contact,
                deadline=deadline,
                relevance_score=min(100, max(0, data.get("relevance_score", 0))),
                confidence=min(100, max(0, data.get("confidence", 0))),
                summary=data.get("summary", "")[:50],
                raw_response=response_text
            )

        except json.JSONDecodeError as e:
            logger.warning(f"JSON解析失败: {e}, 原始响应: {response_text[:100]}")
            # JSON解析失败，返回低置信度结果
            return TenderAnalysisResult(
                is_logistics_company=False,
                industry="未知",
                contact=None,
                deadline=None,
                relevance_score=0,
                confidence=0,
                summary="解析失败",
                raw_response=response_text
            )

    async def analyze_batch(self, tenders: list) -> list:
        """批量分析招标信息"""
        results = []
        for tender in tenders:
            try:
                result = await self.analyze(tender)
                results.append(result)
            except Exception as e:
                logger.error(f"单条分析失败: {e}")
                # 单条失败不影响整体
                results.append(TenderAnalysisResult(
                    is_logistics_company=False,
                    industry="未知",
                    contact=None,
                    deadline=None,
                    relevance_score=0,
                    confidence=0,
                    summary=f"分析失败: {str(e)}"
                ))
        return results
