# 货代直客招标系统重构 - 实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 重构招标情报系统，实现AI驱动的数据分析和质量过滤，产出每日10-20条高质量直客招标信息。

**Architecture:** 采集层(60%官网+30%搜索+10%平台) → AI分析层(GLM5) → 质量过滤层 → 推送层(钉钉)

**Tech Stack:** FastAPI + SQLAlchemy(async) + PostgreSQL + 智谱GLM5 + 钉钉SDK

---

## Phase 1: AI分析层与质量过滤层 (第1-2周)

### Task 1: 创建AI分析服务基础结构

**Files:**
- Create: `src/services/ai_analyzer.py`
- Create: `tests/test_ai_analyzer.py`

**Step 1: 写失败的测试**

```python
# tests/test_ai_analyzer.py
import pytest
from src.services.ai_analyzer import AIAnalyzer, TenderAnalysisResult

@pytest.mark.asyncio
async def test_analyze_tender_returns_structured_result():
    """测试AI分析返回结构化结果"""
    analyzer = AIAnalyzer()

    tender_data = {
        "title": "比亚迪国际物流招标公告",
        "source_url": "https://www.byd.com/purchase/001",
        "content": "比亚迪股份有限公司现面向社会招标国际物流服务商，主要负责出口欧洲市场的海运业务。联系人：张三，电话：13800138000，邮箱：zhangsan@byd.com。截止日期：2026-04-15。"
    }

    result = await analyzer.analyze(tender_data)

    assert isinstance(result, TenderAnalysisResult)
    assert result.is_logistics_company == False
    assert result.industry == "汽车制造"
    assert result.contact is not None
    assert result.contact.phone == "13800138000"
    assert result.relevance_score >= 80
    assert result.confidence >= 70


@pytest.mark.asyncio
async def test_analyze_tender_detects_logistics_company():
    """测试AI识别货代公司"""
    analyzer = AIAnalyzer()

    tender_data = {
        "title": "某某货代公司招聘",
        "source_url": "https://example.com/001",
        "content": "某某国际货运代理有限公司，专业提供海运、空运服务..."
    }

    result = await analyzer.analyze(tender_data)

    assert result.is_logistics_company == True


@pytest.mark.asyncio
async def test_analyze_tender_returns_null_for_missing_fields():
    """测试AI对缺失字段返回null，不编造"""
    analyzer = AIAnalyzer()

    tender_data = {
        "title": "某公司招标",
        "source_url": "https://example.com/002",
        "content": "某公司现招标物流服务商"  # 无联系方式、无截止日期
    }

    result = await analyzer.analyze(tender_data)

    assert result.contact is None
    assert result.deadline is None
    # 置信度应该较低
    assert result.confidence < 70
```

**Step 2: 运行测试验证失败**

Run: `pytest tests/test_ai_analyzer.py -v`
Expected: FAIL (module not found)

**Step 3: 创建AI分析服务**

```python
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
from typing import Optional
from pydantic import BaseModel
import httpx
from datetime import datetime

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
                raise Exception(f"GLM API error: {response.status_code} - {response.text}")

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
                cleaned = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])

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
                except:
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

        except json.JSONDecodeError:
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

    async def analyze_batch(self, tenders: list[dict]) -> list[TenderAnalysisResult]:
        """批量分析招标信息"""
        results = []
        for tender in tenders:
            try:
                result = await self.analyze(tender)
                results.append(result)
            except Exception as e:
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
```

**Step 4: 运行测试验证通过**

Run: `pytest tests/test_ai_analyzer.py -v`
Expected: 测试需要mock GLM API，先跳过真实调用

**Step 5: 提交**

```bash
git add src/services/ai_analyzer.py tests/test_ai_analyzer.py
git commit -m "feat(ai): add AI analyzer service with GLM5 integration"
```

---

### Task 2: 创建质量过滤器

**Files:**
- Create: `src/processors/quality_filter.py`
- Create: `tests/test_quality_filter.py`

**Step 1: 写失败的测试**

```python
# tests/test_quality_filter.py
import pytest
from datetime import datetime, timedelta
from src.processors.quality_filter import QualityFilter, FilterResult, QualityLevel
from src.services.ai_analyzer import TenderAnalysisResult, ContactInfo

@pytest.fixture
def filter_instance():
    return QualityFilter()

@pytest.fixture
def high_quality_result():
    """高质量分析结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(name="张三", phone="13800138000", email="test@test.com"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=85,
        confidence=90,
        summary="比亚迪寻找海运物流服务商"
    )

@pytest.fixture
def logistics_company_result():
    """货代公司结果"""
    return TenderAnalysisResult(
        is_logistics_company=True,
        industry="物流",
        contact=ContactInfo(name="李四", phone="13900139000"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=70,
        confidence=85,
        summary="某某货代公司招标"
    )

@pytest.fixture
def low_relevance_result():
    """低相关性结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="电子",
        contact=None,
        deadline=None,
        relevance_score=30,
        confidence=60,
        summary="某公司采购办公用品"
    )

@pytest.fixture
def expired_result():
    """已过期结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(phone="13800138000"),
        deadline=datetime.now() - timedelta(days=1),  # 昨天过期
        relevance_score=80,
        confidence=85,
        summary="已过期招标"
    )


def test_filter_returns_structured_result(filter_instance, high_quality_result):
    """测试过滤器返回结构化结果"""
    result = filter_instance.filter(high_quality_result)

    assert isinstance(result, FilterResult)
    assert result.level == QualityLevel.A
    assert result.passed == True
    assert len(result.reject_reasons) == 0


def test_filter_rejects_logistics_company(filter_instance, logistics_company_result):
    """测试过滤货代公司"""
    result = filter_instance.filter(logistics_company_result)

    assert result.passed == False
    assert "是货代/物流公司" in result.reject_reasons


def test_filter_rejects_low_relevance(filter_instance, low_relevance_result):
    """测试过滤低相关性"""
    result = filter_instance.filter(low_relevance_result)

    assert result.passed == False
    assert "相关性过低" in result.reject_reasons


def test_filter_rejects_expired(filter_instance, expired_result):
    """测试过滤已过期"""
    result = filter_instance.filter(expired_result)

    assert result.passed == False
    assert "已过期" in result.reject_reasons


def test_filter_classifies_level_b_for_missing_contact(filter_instance):
    """测试缺少联系方式降级为B级"""
    result_without_contact = TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=None,  # 无联系方式
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=85,
        confidence=85,
        summary="无联系方式招标"
    )

    result = filter_instance.filter(result_without_contact)

    assert result.passed == True
    assert result.level == QualityLevel.B
    assert "联系方式缺失" in result.warnings


def test_filter_classifies_level_b_for_low_confidence(filter_instance):
    """测试低置信度降级为B级"""
    low_confidence_result = TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(phone="13800138000"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=80,
        confidence=75,  # 70-80之间
        summary="置信度较低"
    )

    result = filter_instance.filter(low_confidence_result)

    assert result.passed == True
    assert result.level == QualityLevel.B
```

**Step 2: 运行测试验证失败**

Run: `pytest tests/test_quality_filter.py -v`
Expected: FAIL (module not found)

**Step 3: 创建质量过滤器**

```python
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

from enum import Enum
from datetime import datetime
from typing import List
from pydantic import BaseModel
from src.services.ai_analyzer import TenderAnalysisResult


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
            reject_reasons.append(f"相关性过低({analysis_result.relevance_score}<{self.MIN_RELEVANCE_SCORE})")

        # 规则3: 过期过滤
        if analysis_result.deadline and analysis_result.deadline < datetime.now():
            reject_reasons.append("已过期")

        # 有拒绝原因，直接丢弃
        if reject_reasons:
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

        return FilterResult(
            passed=True,
            level=level,
            reject_reasons=reject_reasons,
            warnings=warnings
        )

    def filter_batch(self, results: List[TenderAnalysisResult]) -> dict:
        """
        批量过滤

        Returns:
            {
                "passed": [FilterResult, ...],
                "rejected": [FilterResult, ...],
                "level_a": [FilterResult, ...],
                "level_b": [FilterResult, ...]
            }
        """
        passed = []
        rejected = []
        level_a = []
        level_b = []

        for result in results:
            filter_result = self.filter(result)

            if filter_result.passed:
                passed.append(filter_result)
                if filter_result.level == QualityLevel.A:
                    level_a.append(filter_result)
                else:
                    level_b.append(filter_result)
            else:
                rejected.append(filter_result)

        return {
            "passed": passed,
            "rejected": rejected,
            "level_a": level_a,
            "level_b": level_b
        }
```

**Step 4: 运行测试验证通过**

Run: `pytest tests/test_quality_filter.py -v`
Expected: PASS

**Step 5: 提交**

```bash
git add src/processors/quality_filter.py tests/test_quality_filter.py
git commit -m "feat(filter): add quality filter with A/B/C level classification"
```

---

### Task 3: 扩展数据模型支持AI分析字段

**Files:**
- Modify: `src/models/tender.py`
- Modify: `src/models/database.py`
- Create: `tests/test_tender_model_extended.py`

**Step 1: 写失败的测试**

```python
# tests/test_tender_model_extended.py
import pytest
from datetime import datetime
from src.models.tender import TenderInfo, TenderAnalysis

def test_tender_analysis_model_exists():
    """测试TenderAnalysis模型存在"""
    analysis = TenderAnalysis(
        is_logistics_company=False,
        industry="汽车制造",
        contact_name="张三",
        contact_phone="13800138000",
        contact_email="test@test.com",
        deadline=datetime(2026, 4, 15),
        relevance_score=85,
        confidence=90,
        summary="比亚迪寻找海运物流服务商"
    )

    assert analysis.is_logistics_company == False
    assert analysis.industry == "汽车制造"
    assert analysis.confidence == 90


def test_tender_info_has_analysis_fields():
    """测试TenderInfo包含AI分析字段"""
    tender = TenderInfo(
        title="测试招标",
        company_name="测试公司",
        industry="automotive",
        source_type="official",
        source_url="https://example.com/001",
        publish_date=datetime.now(),
        # AI分析字段
        is_logistics_company=False,
        ai_industry="汽车制造",
        ai_confidence=90,
        ai_relevance_score=85,
        quality_level="A"
    )

    assert tender.is_logistics_company == False
    assert tender.ai_confidence == 90
    assert tender.quality_level == "A"
```

**Step 2: 运行测试验证失败**

Run: `pytest tests/test_tender_model_extended.py -v`
Expected: FAIL (fields not defined)

**Step 3: 扩展TenderInfo模型**

```python
# 修改 src/models/tender.py，添加以下内容

class TenderAnalysis(BaseModel):
    """AI分析结果模型"""
    is_logistics_company: bool = False
    industry: str = "未知"
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    deadline: Optional[datetime] = None
    relevance_score: int = 0
    confidence: int = 0
    summary: str = ""
    analyzed_at: datetime = Field(default_factory=datetime.now)


class TenderInfo(BaseModel):
    """招标信息模型"""
    # ... 保留原有字段 ...

    # AI分析字段（新增）
    is_logistics_company: Optional[bool] = None
    ai_industry: Optional[str] = None
    ai_confidence: Optional[int] = None
    ai_relevance_score: Optional[int] = None
    quality_level: Optional[str] = None  # A/B/C
    ai_summary: Optional[str] = None
    analyzed_at: Optional[datetime] = None

    # 原始内容（用于追溯）
    raw_content: Optional[str] = None
```

**Step 4: 扩展数据库模型**

```python
# 修改 src/models/database.py，在TenderTable中添加字段

class TenderTable(Base):
    """招标信息数据库表"""
    __tablename__ = "tenders"

    # ... 保留原有字段 ...

    # AI分析字段（新增）
    is_logistics_company = Column(Boolean, nullable=True, default=False)
    ai_industry = Column(String(50), nullable=True)
    ai_confidence = Column(Integer, nullable=True)
    ai_relevance_score = Column(Integer, nullable=True)
    quality_level = Column(String(1), nullable=True)  # A/B/C
    ai_summary = Column(String(200), nullable=True)
    analyzed_at = Column(DateTime, nullable=True)

    # 原始内容
    raw_content = Column(Text, nullable=True)
```

**Step 5: 创建数据库迁移脚本**

```python
# scripts/migrate_add_ai_fields.py
"""添加AI分析字段的数据库迁移"""

import asyncio
from sqlalchemy import text
from src.models.database import async_engine

MIGRATION_SQL = """
-- 添加AI分析字段
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS is_logistics_company BOOLEAN DEFAULT FALSE;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_industry VARCHAR(50);
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_confidence INTEGER;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_relevance_score INTEGER;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS quality_level VARCHAR(1);
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_summary VARCHAR(200);
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS analyzed_at TIMESTAMP;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS raw_content TEXT;

-- 添加索引
CREATE INDEX IF NOT EXISTS idx_tenders_quality_level ON tenders(quality_level);
CREATE INDEX IF NOT EXISTS idx_tenders_ai_confidence ON tenders(ai_confidence);
"""

async def migrate():
    async with async_engine.begin() as conn:
        await conn.execute(text(MIGRATION_SQL))
        print("✅ 迁移完成")

if __name__ == "__main__":
    asyncio.run(migrate())
```

**Step 6: 运行测试验证通过**

Run: `pytest tests/test_tender_model_extended.py -v`
Expected: PASS

**Step 7: 提交**

```bash
git add src/models/tender.py src/models/database.py tests/test_tender_model_extended.py scripts/migrate_add_ai_fields.py
git commit -m "feat(models): add AI analysis fields to tender models"
```

---

### Task 4: 创建分析流水线

**Files:**
- Create: `src/processors/analysis_pipeline.py`
- Create: `tests/test_analysis_pipeline.py`

**Step 1: 写失败的测试**

```python
# tests/test_analysis_pipeline.py
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from src.processors.analysis_pipeline import AnalysisPipeline
from src.services.ai_analyzer import TenderAnalysisResult, ContactInfo

@pytest.fixture
def mock_analyzer():
    analyzer = MagicMock()
    analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(phone="13800138000"),
        relevance_score=85,
        confidence=90,
        summary="测试摘要"
    ))
    return analyzer

@pytest.mark.asyncio
async def test_pipeline_processes_tender(mock_analyzer):
    """测试流水线处理单条招标"""
    pipeline = AnalysisPipeline(analyzer=mock_analyzer)

    tender = {
        "title": "比亚迪国际物流招标",
        "source_url": "https://byd.com/001",
        "content": "招标内容..."
    }

    result = await pipeline.process(tender)

    assert result["passed"] == True
    assert result["level"] == "A"
    assert "analysis" in result


@pytest.mark.asyncio
async def test_pipeline_logs_rejection(mock_analyzer):
    """测试流水线记录拒绝原因"""
    # 配置mock返回货代公司
    mock_analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
        is_logistics_company=True,
        industry="物流",
        contact=None,
        relevance_score=70,
        confidence=80,
        summary="货代公司"
    ))

    pipeline = AnalysisPipeline(analyzer=mock_analyzer)
    tender = {"title": "货代招标", "source_url": "...", "content": "..."}

    result = await pipeline.process(tender)

    assert result["passed"] == False
    assert len(result["reject_reasons"]) > 0
```

**Step 2: 运行测试验证失败**

Run: `pytest tests/test_analysis_pipeline.py -v`
Expected: FAIL (module not found)

**Step 3: 创建分析流水线**

```python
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
from typing import Optional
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

        try:
            # Step 1: AI分析
            analysis = await self.analyzer.analyze(tender)

            # Step 2: 质量过滤
            filter_result = self.filter.filter(analysis)

            # Step 3: 记录日志
            if filter_result.passed:
                logger.info(
                    f"招标通过: {tender.get('title', '')[:30]} "
                    f"级别={filter_result.level.value} "
                    f"置信度={analysis.confidence}"
                )
            else:
                logger.info(
                    f"招标拒绝: {tender.get('title', '')[:30]} "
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
            logger.error(f"分析失败: {e}")
            return {
                "passed": False,
                "level": "C",
                "analysis": None,
                "filter_result": None,
                "reject_reasons": [f"分析异常: {str(e)}"],
                "warnings": [],
                "processed_at": processed_at
            }

    async def process_batch(self, tenders: list[dict]) -> dict:
        """
        批量处理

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
```

**Step 4: 运行测试验证通过**

Run: `pytest tests/test_analysis_pipeline.py -v`
Expected: PASS

**Step 5: 提交**

```bash
git add src/processors/analysis_pipeline.py tests/test_analysis_pipeline.py
git commit -m "feat(pipeline): add analysis pipeline integrating AI analyzer and quality filter"
```

---

## Phase 2: 企业库与采集层 (第3-4周)

### Task 5: 创建企业库数据模型

**Files:**
- Create: `src/models/enterprise.py`
- Modify: `src/models/database.py`
- Create: `tests/test_enterprise_model.py`

**Step 1: 写失败的测试**

```python
# tests/test_enterprise_model.py
import pytest
from src.models.enterprise import Enterprise, EnterprisePriority

def test_enterprise_model():
    """测试企业模型"""
    enterprise = Enterprise(
        name="比亚迪股份有限公司",
        industry="汽车制造",
        official_website="https://www.byd.com",
        tender_page_url="https://www.byd.com/purchase/",
        is_export_enterprise=True,
        priority=EnterprisePriority.A
    )

    assert enterprise.name == "比亚迪股份有限公司"
    assert enterprise.priority == EnterprisePriority.A
    assert enterprise.is_export_enterprise == True


def test_enterprise_check_frequency():
    """测试企业检查频率"""
    enterprise_a = Enterprise(name="A公司", priority=EnterprisePriority.A)
    enterprise_b = Enterprise(name="B公司", priority=EnterprisePriority.B)
    enterprise_c = Enterprise(name="C公司", priority=EnterprisePriority.C)

    assert enterprise_a.check_frequency_hours == 2
    assert enterprise_b.check_frequency_hours == 6
    assert enterprise_c.check_frequency_hours == 12
```

**Step 2-5: 实现模型并提交**

（完整代码省略，遵循相同模式）

---

### Task 6: 创建官网采集器

**Files:**
- Create: `src/collectors/official_site_collector_v2.py`
- Create: `tests/test_official_collector_v2.py`

**Step 1-5: 实现**

（完整代码省略）

---

### Task 7: 创建企业发现服务

**Files:**
- Create: `src/services/enterprise_discovery.py`
- Create: `tests/test_enterprise_discovery.py`

（完整代码省略）

---

## Phase 3: 日志系统与推送层 (第5-6周)

### Task 8: 创建日志系统

**Files:**
- Create: `src/utils/logger.py`
- Create: `src/services/log_analyzer.py`
- Create: `tests/test_logger.py`

（完整代码省略）

---

### Task 9: 创建优化建议生成器

**Files:**
- Create: `src/services/optimization_suggester.py`
- Create: `tests/test_optimization_suggester.py`

（完整代码省略）

---

### Task 10: 重构推送服务

**Files:**
- Modify: `src/services/dingtalk_webhook.py`
- Modify: `src/services/dingtalk.py`
- Create: `src/services/dingtalk_approval.py`
- Create: `tests/test_dingtalk_push.py`

（完整代码省略）

---

## Phase 4: 集成与优化 (第7-8周)

### Task 11: 创建调度器

**Files:**
- Create: `scripts/run_refactored_scheduler.py`
- Create: `tests/test_scheduler.py`

（完整代码省略）

---

### Task 12: 端到端测试

**Files:**
- Create: `tests/test_e2e_pipeline.py`

（完整代码省略）

---

## 验收标准

### Phase 1 完成标准
- [ ] AI分析服务可用，返回结构化结果
- [ ] 质量过滤器正确分级（A/B/C）
- [ ] 数据模型支持AI分析字段
- [ ] 分析流水线集成测试通过

### Phase 2 完成标准
- [ ] 企业库表创建完成
- [ ] 可导入初始企业数据（100+家）
- [ ] 官网采集器可采集单页招标
- [ ] 企业发现服务可生成新企业

### Phase 3 完成标准
- [ ] 日志系统记录所有层级日志
- [ ] 优化建议每12小时生成
- [ ] 钉钉推送A级招标成功
- [ ] 审批流程可交互

### Phase 4 完成标准
- [ ] 调度器稳定运行
- [ ] 端到端测试通过
- [ ] 数据质量达到商用标准（有效数据>50%）
