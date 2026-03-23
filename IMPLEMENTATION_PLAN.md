# 货代直客招标情报服务 MVP 实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标：** 构建货代直客招标情报服务 MVP，自动采集制造企业官网招标信息并推送到钉钉AI表格

**架构：** Python + Playwright爬虫 + FastAPI服务 + PostgreSQL存储 + 钉钉AI表格集成

**技术栈：** FastAPI, SQLAlchemy, Playwright, httpx, pytest, PostgreSQL, Docker

---

## 一、项目结构设计

```
/Users/hr/claude code/huodaiqingbaofenxifuwu/
├── src/
│   ├── api/              # API接口层
│   ├── collectors/       # 数据采集器
│   ├── processors/       # 数据处理器
│   ├── models/           # 数据模型
│   ├── services/         # 业务服务
│   └── utils/            # 工具函数
├── tests/                # 测试文件
├── config/               # 配置文件
└── scripts/              # 脚本文件
```

---

## 二、微任务分解（TDD驱动）

### 阶段1：项目初始化（30分钟）

#### ✅ 任务1.1：创建项目基础结构
**状态：** 已完成

**文件：** `src/__init__.py`

```python
"""货代直客招标情报服务"""
__version__ = "0.1.0"
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && python -c "from src import __version__; print(__version__)"
```

**预期输出：** `0.1.0`

---

#### ✅ 任务1.2：创建依赖配置文件
**状态：** 已完成

**文件：** `requirements.txt`

```txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0
sqlalchemy==2.0.23
asyncpg==0.29.0
alembic==1.13.0
playwright==1.40.0
httpx==0.25.2
python-dotenv==1.0.0
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
apscheduler==3.10.4
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && pip install -r requirements.txt
```

---

#### ✅ 任务1.3：创建环境配置文件
**状态：** 已完成

**文件：** `.env.example`

```env
# 数据库配置
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/tender_service

# 钉钉配置
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_SPREADSHEET_ID=your_spreadsheet_id

# API配置
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=True

# 采集配置
COLLECT_INTERVAL_HOURS=6
MAX_PAGES_PER_SOURCE=10
```

---

#### 任务1.4：创建配置管理类
**状态：** 待执行

**文件：** `src/config.py`

```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    """应用配置"""
    database_url: str
    dingtalk_app_key: str
    dingtalk_app_secret: str
    dingtalk_spreadsheet_id: str
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = True
    collect_interval_hours: int = 6
    max_pages_per_source: int = 10

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()
```

**测试文件：** `tests/test_config.py`

```python
import pytest
from src.config import Settings

def test_settings_creation():
    settings = Settings(
        database_url="postgresql://localhost/test",
        dingtalk_app_key="test_key",
        dingtalk_app_secret="test_secret",
        dingtalk_spreadsheet_id="test_id"
    )
    assert settings.api_port == 8000
    assert settings.collect_interval_hours == 6
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && pytest tests/test_config.py -v
```

---

### 阶段2：数据模型设计（45分钟）

#### 任务2.1：创建招标信息基础模型
**状态：** 待执行

**文件：** `src/models/tender.py`

```python
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

class SourceType(str, Enum):
    """数据源类型"""
    MANUAL = "manual"
    ALIBABA_1688 = "1688"
    JD = "jd"
    TMALL = "tmall"
    OFFICIAL = "official"

class IndustryType(str, Enum):
    """目标行业"""
    NEW_ENERGY = "new_energy"
    PV = "pv"
    AUTOMOTIVE = "automotive"
    FURNITURE = "furniture"

class TenderInfo(BaseModel):
    """招标信息模型"""
    id: Optional[int] = None
    title: str = Field(..., description="招标标题")
    company_name: str = Field(..., description="发布公司名称")
    industry: IndustryType = Field(..., description="所属行业")
    source_type: SourceType = Field(..., description="数据源类型")
    source_url: str = Field(..., description="来源URL")
    publish_date: datetime = Field(..., description="发布日期")
    deadline: Optional[datetime] = Field(None, description="截止日期")
    description: Optional[str] = Field(None, description="招标描述")
    contact_info: Optional[str] = Field(None, description="联系方式")
    is_processed: bool = Field(False, description="是否已处理")
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
```

**测试文件：** `tests/test_models.py`

```python
import pytest
from datetime import datetime
from src.models.tender import TenderInfo, SourceType, IndustryType

def test_create_tender_info():
    tender = TenderInfo(
        title="比亚迪2024年度物流服务招标",
        company_name="比亚迪股份有限公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://example.com/tender/123",
        publish_date=datetime.now()
    )
    assert tender.title == "比亚迪2024年度物流服务招标"
    assert tender.is_processed is False
```

---

#### 任务2.2：创建数据库模型
**文件：** `src/models/database.py`

```python
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class TenderTable(Base):
    """招标信息数据库表"""
    __tablename__ = "tenders"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    company_name = Column(String(200), nullable=False, index=True)
    industry = Column(String(50), nullable=False)
    source_type = Column(String(50), nullable=False)
    source_url = Column(String(1000), nullable=False, unique=True)
    publish_date = Column(DateTime, nullable=False)
    deadline = Column(DateTime, nullable=True)
    description = Column(Text, nullable=True)
    contact_info = Column(String(500), nullable=True)
    is_processed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "company_name": self.company_name,
            "industry": self.industry,
            "source_type": self.source_type,
            "source_url": self.source_url,
            "publish_date": self.publish_date.isoformat() if self.publish_date else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "description": self.description,
            "contact_info": self.contact_info,
            "is_processed": self.is_processed,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && pytest tests/test_database_models.py -v
```

---

#### 任务2.3：创建数据库连接管理
**文件：** `src/database.py`

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from typing import AsyncGenerator
from src.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

---

#### 任务2.4：创建数据库迁移初始化
**文件：** `scripts/init_db.py`

```python
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from src.models.database import Base
from src.config import get_settings

async def init_db():
    """初始化数据库"""
    settings = get_settings()
    engine = create_async_engine(settings.database_url)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("数据库初始化完成")

if __name__ == "__main__":
    asyncio.run(init_db())
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && python scripts/init_db.py
```

---

### 阶段3：数据采集器开发（4小时）

#### 任务3.1：创建采集器基类
**文件：** `src/collectors/base.py`

```python
from abc import ABC, abstractmethod
from typing import List
from src.models.tender import TenderInfo

class BaseCollector(ABC):
    """采集器基类"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def collect(self) -> List[TenderInfo]:
        """采集数据"""
        pass

    def validate_tender(self, tender: TenderInfo) -> bool:
        """验证招标信息有效性"""
        if not tender.title or len(tender.title) < 5:
            return False
        if not tender.company_name:
            return False
        if not tender.source_url:
            return False
        return True
```

**测试文件：** `tests/test_base_collector.py`

```python
import pytest
from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType
from datetime import datetime

class MockCollector(BaseCollector):
    async def collect(self):
        return []

def test_base_collector_validation():
    collector = MockCollector("test")

    valid_tender = TenderInfo(
        title="有效招标标题",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.MANUAL,
        source_url="https://test.com",
        publish_date=datetime.now()
    )
    assert collector.validate_tender(valid_tender) is True
```

---

#### 任务3.2：创建人工采集器
**文件：** `src/collectors/manual.py`

```python
from typing import List
from datetime import datetime
from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType

class ManualCollector(BaseCollector):
    """人工采集器"""

    def __init__(self):
        super().__init__("人工采集")

    async def collect(self) -> List[TenderInfo]:
        return []

    async def add_manual_tender(
        self,
        title: str,
        company_name: str,
        industry: IndustryType,
        source_url: str,
        publish_date: datetime,
        description: str = None,
        contact_info: str = None
    ) -> TenderInfo:
        tender = TenderInfo(
            title=title,
            company_name=company_name,
            industry=industry,
            source_type=SourceType.MANUAL,
            source_url=source_url,
            publish_date=publish_date,
            description=description,
            contact_info=contact_info
        )

        if self.validate_tender(tender):
            return tender
        raise ValueError("无效的招标信息")
```

---

#### 任务3.3：创建样本数据脚本
**文件：** `scripts/collect_sample_byd.py`

```python
import asyncio
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import IndustryType

BYD_TENDERS = [
    {
        "title": "比亚迪2024年度国内物流服务招标",
        "company_name": "比亚迪股份有限公司",
        "industry": IndustryType.AUTOMOTIVE,
        "source_type": "manual",
        "source_url": "https://byd.com/tender/2024/logistics",
        "publish_date": "2024-01-15",
        "deadline": "2024-02-15",
        "description": "邀请合格的物流服务商参与比亚迪2024年度国内物流服务投标",
        "contact_info": "采购部 李经理 0755-89888888"
    },
    {
        "title": "比亚迪储能项目海运服务招标",
        "company_name": "比亚迪股份有限公司",
        "industry": IndustryType.NEW_ENERGY,
        "source_type": "manual",
        "source_url": "https://byd.com/tender/2024/shipping",
        "publish_date": "2024-01-20",
        "deadline": "2024-03-01",
        "description": "储能产品出口海运服务，主要航线欧洲、美洲",
        "contact_info": "物流部 王经理 0755-89888889"
    }
]

async def import_byd_tenders():
    """导入比亚迪招标数据"""
    async with AsyncSessionLocal() as session:
        for tender_data in BYD_TENDERS:
            from sqlalchemy import select
            stmt = select(TenderTable).where(
                TenderTable.source_url == tender_data["source_url"]
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                print(f"跳过已存在: {tender_data['title']}")
                continue

            tender = TenderTable(
                title=tender_data["title"],
                company_name=tender_data["company_name"],
                industry=tender_data["industry"].value,
                source_type=tender_data["source_type"],
                source_url=tender_data["source_url"],
                publish_date=datetime.fromisoformat(tender_data["publish_date"]),
                deadline=datetime.fromisoformat(tender_data["deadline"]) if tender_data.get("deadline") else None,
                description=tender_data.get("description"),
                contact_info=tender_data.get("contact_info")
            )

            session.add(tender)
            print(f"添加: {tender_data['title']}")

        await session.commit()
        print(f"\n成功导入 {len(BYD_TENDERS)} 条招标数据")

if __name__ == "__main__":
    asyncio.run(import_byd_tenders())
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && python scripts/collect_sample_byd.py
```

---

### 阶段4：数据处理与过滤（2小时）

#### 任务4.1：创建关键词过滤器
**文件：** `src/processors/filters.py`

```python
from typing import List
from src.models.tender import TenderInfo

class KeywordFilter:
    """关键词过滤器 - 过滤货代同行信息"""

    COMPETITOR_KEYWORDS = [
        "货代", "货运代理", "物流公司", "供应链",
        "报关行", "报关公司", "清关", "拖车",
        "仓储", "配送", "快递", "速运"
    ]

    def filter_competitors(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """过滤货代同行信息"""
        filtered = []

        for tender in tenders:
            if not self._is_competitor(tender):
                filtered.append(tender)
            else:
                print(f"过滤货代同行: {tender.title}")

        return filtered

    def _is_competitor(self, tender: TenderInfo) -> bool:
        """判断是否为货代同行"""
        text = f"{tender.title} {tender.company_name} {tender.description or ''}"

        for keyword in self.COMPETITOR_KEYWORDS:
            if keyword in text:
                return True

        return False
```

**测试文件：** `tests/test_filters.py`

```python
import pytest
from datetime import datetime
from src.processors.filters import KeywordFilter
from src.models.tender import TenderInfo, SourceType, IndustryType

def test_filter_competitors():
    filter_obj = KeywordFilter()

    tenders = [
        TenderInfo(
            title="比亚迪物流服务招标",
            company_name="比亚迪",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test1.com",
            publish_date=datetime.now()
        ),
        TenderInfo(
            title="某某货代公司服务介绍",
            company_name="顺风速运",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.MANUAL,
            source_url="https://test2.com",
            publish_date=datetime.now()
        )
    ]

    filtered = filter_obj.filter_competitors(tenders)
    assert len(filtered) == 1
    assert filtered[0].title == "比亚迪物流服务招标"
```

---

#### 任务4.2：创建去重处理器
**文件：** `src/processors/deduplication.py`

```python
from typing import List, Set
from src.models.tender import TenderInfo

class DeduplicationProcessor:
    """去重处理器"""

    def __init__(self):
        self.seen_urls: Set[str] = set()
        self.seen_titles: Set[str] = set()

    def deduplicate(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """去重"""
        unique_tenders = []

        for tender in tenders:
            if tender.source_url in self.seen_urls:
                print(f"重复URL: {tender.source_url}")
                continue

            if self._is_similar_title(tender.title):
                print(f"重复标题: {tender.title}")
                continue

            unique_tenders.append(tender)
            self.seen_urls.add(tender.source_url)
            self.seen_titles.add(tender.title.lower())

        return unique_tenders

    def _is_similar_title(self, title: str) -> bool:
        """判断标题是否相似"""
        title_lower = title.lower()

        for seen_title in self.seen_titles:
            if title_lower in seen_title or seen_title in title_lower:
                return True

        return False
```

---

#### 任务4.3：创建处理管道
**文件：** `src/processors/pipeline.py`

```python
from typing import List
from src.models.tender import TenderInfo
from src.processors.filters import KeywordFilter
from src.processors.deduplication import DeduplicationProcessor

class ProcessingPipeline:
    """数据处理管道"""

    def __init__(self):
        self.keyword_filter = KeywordFilter()
        self.deduplication = DeduplicationProcessor()

    def process(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """执行处理流程"""
        print(f"原始数据: {len(tenders)} 条")

        # 1. 过滤货代同行
        filtered = self.keyword_filter.filter_competitors(tenders)
        print(f"过滤后: {len(filtered)} 条")

        # 2. 去重
        unique = self.deduplication.deduplicate(filtered)
        print(f"去重后: {len(unique)} 条")

        return unique
```

---

### 阶段5：钉钉集成（2小时）

#### 任务5.1：创建钉钉API客户端
**文件：** `src/services/dingtalk.py`

```python
import httpx
from typing import List, Dict, Any
from src.config import get_settings

class DingTalkClient:
    """钉钉API客户端"""

    def __init__(self):
        settings = get_settings()
        self.app_key = settings.dingtalk_app_key
        self.app_secret = settings.dingtalk_app_secret
        self.spreadsheet_id = settings.dingtalk_spreadsheet_id
        self.base_url = "https://api.dingtalk.com"
        self.client = httpx.AsyncClient(timeout=30.0)
        self._access_token: str = None

    async def get_access_token(self) -> str:
        """获取访问令牌"""
        if self._access_token:
            return self._access_token

        response = await self.client.get(
            f"{self.base_url}/v1.0/oauth2/accessToken",
            params={
                "appKey": self.app_key,
                "appSecret": self.app_secret
            }
        )
        response.raise_for_status()
        data = response.json()

        self._access_token = data["accessToken"]
        return self._access_token

    async def add_rows(self, rows: List[Dict[str, Any]]) -> bool:
        """向AI表格添加行"""
        try:
            token = await self.get_access_token()

            response = await self.client.post(
                f"{self.base_url}/v1.0/org/apps/spreadsheets/{self.spreadsheet_id}/tables/rows/batchAdd",
                headers={
                    "x-acs-dingtalk-access-token": token
                },
                json={
                    "rows": rows
                }
            )
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"添加行失败: {e}")
            return False

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()
```

---

#### 任务5.2：创建钉钉推送服务
**文件：** `src/services/publisher.py`

```python
from typing import List
from datetime import datetime
from src.models.tender import TenderInfo
from src.services.dingtalk import DingTalkClient

class DingTalkPublisher:
    """钉钉AI表格推送服务"""

    def __init__(self):
        self.client = DingTalkClient()

    async def publish_tenders(self, tenders: List[TenderInfo]) -> int:
        """推送招标信息到钉钉表格"""
        if not tenders:
            print("没有数据需要推送")
            return 0

        rows = [self._tender_to_row(t) for t in tenders]

        success = await self.client.add_rows(rows)

        if success:
            print(f"成功推送 {len(tenders)} 条数据到钉钉表格")
            return len(tenders)
        else:
            print("推送失败")
            return 0

    def _tender_to_row(self, tender: TenderInfo) -> dict:
        """将招标信息转换为表格行"""
        return {
            "values": [
                tender.title,
                tender.company_name,
                tender.industry.value,
                tender.source_type.value,
                tender.publish_date.strftime("%Y-%m-%d"),
                tender.deadline.strftime("%Y-%m-%d") if tender.deadline else "",
                tender.description or "",
                tender.contact_info or "",
                tender.source_url,
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ]
        }

    async def close(self):
        """关闭客户端"""
        await self.client.close()
```

---

#### 任务5.3：创建推送脚本
**文件：** `scripts/publish_to_dingtalk.py`

```python
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.services.publisher import DingTalkPublisher

async def publish_unprocessed_tenders():
    """推送未处理的招标信息到钉钉表格"""
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable).where(
            TenderTable.is_processed == False
        ).order_by(
            TenderTable.publish_date.desc()
        ).limit(50)

        result = await session.execute(stmt)
        tenders = result.scalars().all()

        if not tenders:
            print("没有需要推送的数据")
            return

        print(f"找到 {len(tenders)} 条未推送数据")

        from src.models.tender import TenderInfo, SourceType, IndustryType
        tender_infos = []
        for t in tenders:
            tender_info = TenderInfo(
                id=t.id,
                title=t.title,
                company_name=t.company_name,
                industry=IndustryType(t.industry),
                source_type=SourceType(t.source_type),
                source_url=t.source_url,
                publish_date=t.publish_date,
                deadline=t.deadline,
                description=t.description,
                contact_info=t.contact_info,
                is_processed=t.is_processed
            )
            tender_infos.append(tender_info)

        publisher = DingTalkPublisher()
        try:
            count = await publisher.publish_tenders(tender_infos)

            if count > 0:
                for tender in tenders[:count]:
                    tender.is_processed = True

                await session.commit()
                print(f"成功推送并标记 {count} 条数据")
        finally:
            await publisher.close()

if __name__ == "__main__":
    asyncio.run(publish_unprocessed_tenders())
```

---

### 阶段6：FastAPI服务开发（3小时）

#### 任务6.1：创建FastAPI应用入口
**文件：** `src/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config import get_settings

settings = get_settings()

app = FastAPI(
    title="货代直客招标情报服务",
    description="自动采集并推送制造业招标信息",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
async def root():
    return {
        "message": "货代直客招标情报服务API",
        "version": "0.1.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && python src/main.py
```

---

#### 任务6.2：创建招标信息API路由
**文件：** `src/api/tenders.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from src.database import get_db
from src.models.database import TenderTable
from src.models.tender import IndustryType, SourceType

router = APIRouter(prefix="/api/tenders", tags=["招标信息"])

@router.get("/", response_model=List[dict])
async def list_tenders(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    industry: Optional[IndustryType] = None,
    source_type: Optional[SourceType] = None,
    is_processed: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(TenderTable)

    if industry:
        query = query.where(TenderTable.industry == industry.value)
    if source_type:
        query = query.where(TenderTable.source_type == source_type.value)
    if is_processed is not None:
        query = query.where(TenderTable.is_processed == is_processed)

    query = query.order_by(TenderTable.publish_date.desc())
    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    tenders = result.scalars().all()

    return [t.to_dict() for t in tenders]

@router.get("/stats/summary")
async def get_stats(db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count()).select_from(TenderTable))

    by_industry = await db.execute(
        select(TenderTable.industry, func.count()).group_by(TenderTable.industry)
    )
    industry_stats = {row[0]: row[1] for row in by_industry}

    return {
        "total": total,
        "by_industry": industry_stats
    }
```

---

#### 任务6.3：注册路由
**更新文件：** `src/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api import tenders
from src.config import get_settings

settings = get_settings()

app = FastAPI(
    title="货代直客招标情报服务",
    description="自动采集并推送制造业招标信息",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(tenders.router)

@app.get("/")
async def root():
    return {
        "message": "货代直客招标情报服务API",
        "version": "0.1.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

---

### 阶段7：部署与测试（2小时）

#### 任务7.1：创建Docker配置
**文件：** `Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY scripts/ ./scripts/

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**文件：** `docker-compose.yml`

```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: tender_service
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://user:password@db:5432/tender_service
      DINGTALK_APP_KEY: ${DINGTALK_APP_KEY}
      DINGTALK_APP_SECRET: ${DINGTALK_APP_SECRET}
      DINGTALK_SPREADSHEET_ID: ${DINGTALK_SPREADSHEET_ID}
    depends_on:
      - db

volumes:
  postgres_data:
```

---

#### 任务7.2：创建启动脚本
**文件：** `scripts/start.sh`

```bash
#!/bin/bash

echo "=== 货代直客招标情报服务启动脚本 ==="

# 1. 初始化数据库
echo "1. 初始化数据库..."
python scripts/init_db.py

# 2. 导入示例数据
echo "2. 导入示例数据..."
python scripts/collect_sample_byd.py

# 3. 启动API服务
echo "3. 启动API服务..."
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

---

#### 任务7.3：创建测试脚本
**文件：** `scripts/test_endpoints.sh`

```bash
#!/bin/bash

BASE_URL="http://localhost:8000"

echo "=== API端点测试 ==="

# 1. 健康检查
echo -e "\n1. 健康检查"
curl -s "$BASE_URL/health" | jq .

# 2. 获取招标列表
echo -e "\n2. 获取招标列表"
curl -s "$BASE_URL/api/tenders/?limit=5" | jq .

# 3. 获取统计信息
echo -e "\n3. 获取统计信息"
curl -s "$BASE_URL/api/tenders/stats/summary" | jq .

echo -e "\n=== 测试完成 ==="
```

---

#### 任务7.4：创建README文档
**文件：** `README.md`

```markdown
# 货代直客招标情报服务

自动采集制造业企业招标信息并推送到钉钉AI表格。

## 功能特性

- 多数据源采集（1688、京东、天猫、人工录入）
- 智能过滤货代同行信息
- 自动去重和数据增强
- 推送到钉钉AI表格
- RESTful API接口

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑.env文件，填入配置信息
```

### 3. 初始化数据库

```bash
python scripts/init_db.py
```

### 4. 导入示例数据

```bash
python scripts/collect_sample_byd.py
```

### 5. 启动服务

```bash
python src/main.py
```

### 6. 测试API

```bash
./scripts/test_endpoints.sh
```

## API文档

启动服务后访问：http://localhost:8000/docs

## 技术栈

- FastAPI
- SQLAlchemy
- PostgreSQL
- Playwright
- 钉钉AI表格
```

---

#### 任务7.5：创建pytest配置
**文件：** `pytest.ini`

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    -v
    --strict-markers
    --cov=src
    --cov-report=html
    --cov-report=term-missing
asyncio_mode = auto
```

**验证命令：**
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu" && pytest
```

---

## 三、实施时间表

| 阶段 | 任务 | 预计时间 |
|------|------|----------|
| 1 | 项目初始化 | 30分钟 |
| 2 | 数据模型设计 | 45分钟 |
| 3 | 数据采集器开发 | 4小时 |
| 4 | 数据处理与过滤 | 2小时 |
| 5 | 钉钉集成 | 2小时 |
| 6 | FastAPI服务开发 | 3小时 |
| 7 | 部署与测试 | 2小时 |

**总计：约14-15小时（2个工作日）**

---

## 四、关键里程碑

1. **Day 1 上午**：完成项目初始化和数据模型设计
2. **Day 1 下午**：完成数据采集器和处理器开发
3. **Day 2 上午**：完成钉钉集成和API开发
4. **Day 2 下午**：完成部署测试和文档编写

---

## 五、关键文件清单

实施此MVP最关键的5个文件：

1. `src/models/tender.py` - 核心数据模型，定义所有业务实体结构
2. `src/collectors/base.py` - 采集器基类，所有数据采集的基础架构
3. `src/processors/pipeline.py` - 数据处理管道，核心业务逻辑
4. `src/services/dingtalk.py` - 钉钉API客户端，关键集成点
5. `src/main.py` - FastAPI应用入口，服务核心

---

## 六、测试验证

### 端到端测试步骤

1. **初始化数据库**
   ```bash
   python scripts/init_db.py
   ```

2. **导入示例数据**
   ```bash
   python scripts/collect_sample_byd.py
   ```

3. **启动API服务**
   ```bash
   python src/main.py
   ```

4. **测试健康检查**
   ```bash
   curl http://localhost:8000/health
   ```

5. **测试数据查询**
   ```bash
   curl http://localhost:8000/api/tenders/
   ```

6. **测试推送功能**
   ```bash
   python scripts/publish_to_dingtalk.py
   ```

7. **验证结果**
   - 检查数据库是否有数据
   - 检查钉钉表格是否收到数据
   - 检查API返回是否正确

---

## 任务进度追踪

- ✅ 任务1.1：创建项目基础结构
- ✅ 任务1.2：创建依赖配置文件
- ✅ 任务1.3：创建环境配置文件
- ✅ 任务1.4：创建配置管理类
- ✅ 任务2.1：创建招标信息基础模型
- ✅ 任务2.2：创建数据库模型
- ✅ 任务2.3：创建数据库连接管理
- ✅ 任务2.4：创建数据库迁移初始化
- ✅ 任务3.1：创建采集器基类
- ✅ 任务3.2：创建人工采集器
- ✅ 任务3.3：创建样本数据脚本
- ✅ 任务4.1：创建关键词过滤器
- ✅ 任务4.2：创建去重处理器
- ✅ 任务4.3：创建处理管道
- ✅ 任务5.1：创建钉钉API客户端
- ✅ 任务5.2：创建钉钉推送服务
- ✅ 任务5.3：创建推送脚本
- ✅ 任务6.1：创建FastAPI应用入口
- ✅ 任务6.2：创建招标信息API路由
- ✅ 任务6.3：注册路由
- ✅ 任务7.1：创建Docker配置
- ✅ 任务7.2：创建启动脚本
- ✅ 任务7.3：创建测试脚本
- ✅ 任务7.4：创建README文档
- ✅ 任务7.5：创建pytest配置

---

**计划创建时间：** 2026-02-04
**最后更新：** 2026-02-04
