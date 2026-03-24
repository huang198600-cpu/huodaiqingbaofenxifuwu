# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.
#中文回复

## 项目概述

**货代直客招标情报服务** - 自动采集制造业企业招标信息，智能过滤货代同行，推送到钉钉 AI 表格。

**核心价值**: 帮助货代公司直接对接有出口需求的制造企业，过滤货代同行转包信息。

**技术栈**: FastAPI + SQLAlchemy (async) + PostgreSQL + httpx + BeautifulSoup + 智谱GLM5 + 钉钉 SDK + Tavily API

**核心原则**: 不造数据，宁缺毋滥。字段缺失就标注缺失，不编造、不猜测。

---

## 常用命令

### 环境初始化

```bash
pip install -r requirements.txt
playwright install  # 动态网站采集需要
cp .env.example .env
python scripts/init_db.py  # 初始化数据库
```

### 重构调度器（推荐）

```bash
# 运行单个任务
python scripts/run_refactored_scheduler.py official     # 官网采集
python scripts/run_refactored_scheduler.py search       # 智能搜索
python scripts/run_refactored_scheduler.py discovery    # 企业发现
python scripts/run_refactored_scheduler.py analysis     # AI分析流水线
python scripts/run_refactored_scheduler.py optimization # 优化建议
python scripts/run_refactored_scheduler.py push         # 推送A级招标
python scripts/run_refactored_scheduler.py full         # 完整流水线

# 运行定时调度器
python scripts/run_refactored_scheduler.py schedule
```

### 传统调度器

```bash
python scripts/run_scheduler.py official    # 官网采集
python scripts/run_scheduler.py search      # 智能搜索
python scripts/run_scheduler.py discovery   # 企业发现
python scripts/run_scheduler.py full        # 完整流水线
python scripts/run_scheduler.py schedule    # 定时调度
```

### 数据采集

```bash
# Tavily 智能搜索
python scripts/collect_with_tavily.py company 比亚迪
python scripts/collect_with_tavily.py industry automotive
python scripts/collect_with_tavily.py keywords "国际物流 招标 2026"

# 传统采集器
python scripts/collect_from_bidcenters.py
python scripts/collect_and_push_multi.py      # 采集并推送
python scripts/collect_and_push_multi.py --dry-run

# 官网采集
python scripts/test_single_enterprise.py      # 单个企业
python scripts/test_all_enterprises.py        # 所有企业
python scripts/test_parallel_agents.py        # 并行采集（4代理）
```

### 反馈系统

```bash
python scripts/sync_feedback.py               # 同步钉钉反馈
python scripts/analyze_and_optimize.py        # 分析并生成优化建议
```

### 测试

```bash
pytest                                    # 运行所有测试
pytest tests/test_filters.py -v          # 单个测试文件
pytest tests/test_ai_analyzer.py -v      # AI分析器测试
pytest tests/test_quality_filter.py -v   # 质量过滤器测试
pytest tests/test_analysis_pipeline.py -v # 分析流水线测试
pytest tests/test_deduplication_enhanced.py -v  # 三层去重测试
pytest --cov=src --cov-report=html       # 覆盖率报告
```

### 数据库迁移

```bash
# 执行去重哈希字段迁移
python scripts/migrations/add_dedup_hashes.py          # 执行迁移
python scripts/migrations/add_dedup_hashes.py --status  # 查看状态
python scripts/migrations/add_dedup_hashes.py --dry-run # 预览模式
python scripts/migrations/add_dedup_hashes.py --rollback  # 回滚
```

### 服务

```bash
python src/main.py                       # API 服务
uvicorn src.main:app --reload            # 开发模式
python src/services/webhook_minimal.py   # Webhook 服务
```

---

## 核心架构

### 数据流

```
┌──────────────────────────────────────────────────────────────────┐
│  采集层 (Collectors)                                              │
│  • OfficialSiteCollector: 官网采集 (Tier 1 - 高信任度)            │
│  • SmartSearcher: 智能搜索 (Tier 2 - 发现新机会)                  │
│  • EnterpriseDiscovery: 企业发现器                                │
└──────────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│  Layer 1: 内存去重 (DeduplicationProcessor)                       │
│  • URL SHA256 签名去重                                            │
│  • 标题 MD5 签名 + 相似度检测 (阈值 0.85)                         │
└──────────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│  AI分析层 (AIAnalyzer)                                            │
│  • 同行识别 - 判断是否为货代/物流公司                             │
│  • 行业分类 - 归类到具体行业（汽车、电子、化工等）                │
│  • 字段提取 - 提取联系方式、截止日期                              │
│  • 相关性打分 - 判断国际物流招标相关性 (0-100)                    │
│  • 置信度 - 返回分析置信度 (0-100)                                │
└──────────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│  质量过滤层 (QualityFilter)                                       │
│  • A级（自动推送）：confidence>=80, 有联系方式, 未过期            │
│  • B级（人工审核）：confidence 70-80, 或联系方式缺失              │
│  • C级（丢弃）：同行 / 相关性<60 / 已过期                         │
└──────────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│  Layer 2: 数据库去重 (TenderTable)                                │
│  • source_url_hash (SHA256, unique)                               │
│  • title_hash (MD5, index)                                        │
└──────────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│  Layer 3: 推送去重 (DingTalkRecordChecker)                        │
│  • 缓存钉钉表格已存在记录 (TTL 30分钟)                            │
│  • 推送前检查，防止重复推送                                       │
└──────────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│  推送层 (Push Dispatcher)                                         │
│  • 钉钉群机器人 (Webhook) - A级招标实时推送                       │
│  • 钉钉 AI 表格 (SDK) - 数据存储和展示                            │
│  • 钉钉审批服务 - B级招标提交人工审核                             │
└──────────────────────────────────────────────────────────────────┘
```

### 目录职责

| 目录 | 职责 |
|-----|------|
| `src/collectors/` | 数据采集器，继承 `BaseCollector` |
| `src/processors/` | 数据处理：AI分析 (`analysis_pipeline.py`)、质量过滤 (`quality_filter.py`)、去重 (`deduplication.py`) |
| `src/services/` | 业务服务：AI分析、钉钉、搜索、推送、反馈、日志分析、优化建议、记录检查器 |
| `src/models/` | Pydantic 业务模型 (`tender.py`) + SQLAlchemy ORM (`database.py`) |
| `src/api/` | FastAPI 路由 |
| `src/utils/` | 工具类：结构化日志 (`logger.py`)、URL规范化 (`url_normalizer.py`)、标题相似度 (`title_similarity.py`) |
| `src/orchestrator.py` | 采集调度器，协调所有采集任务 |
| `scripts/migrations/` | 数据库迁移脚本 |

---

## 关键架构细节

### 1. AI分析层 (`src/services/ai_analyzer.py`)

使用智谱GLM5分析招标信息，返回结构化结果：

```python
from src.services.ai_analyzer import AIAnalyzer, TenderAnalysisResult

analyzer = AIAnalyzer()  # 需要 GLM_API_KEY 环境变量
result = await analyzer.analyze({
    "title": "比亚迪国际物流招标",
    "source_url": "https://byd.com/tender/001",
    "content": "招标内容..."
})
# result.is_logistics_company, result.industry, result.contact, result.confidence
```

### 2. 质量过滤层 (`src/processors/quality_filter.py`)

三级分类系统：

```python
from src.processors.quality_filter import QualityFilter, QualityLevel

filter = QualityFilter()
result = filter.filter(analysis_result)
# result.level == QualityLevel.A  # 自动推送
# result.level == QualityLevel.B  # 人工审核
# result.level == QualityLevel.C  # 丢弃
```

### 3. 分析流水线 (`src/processors/analysis_pipeline.py`)

整合AI分析和质量过滤：

```python
from src.processors.analysis_pipeline import AnalysisPipeline

pipeline = AnalysisPipeline()
result = await pipeline.process(tender_data)
# result["passed"], result["level"], result["analysis"]
```

### 4. 异步数据库模式

```python
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select

async with async_session_maker() as session:
    stmt = select(TenderTable).where(TenderTable.is_processed == False)
    result = await session.execute(stmt)
    tenders = result.scalars().all()
```

### 5. 数据模型分离

- **业务模型** (`src/models/tender.py`): Pydantic，用于 API 和业务逻辑
- **数据库模型** (`src/models/database.py`): SQLAlchemy ORM，用于持久化
- **TenderInfo** 包含AI分析字段：`is_logistics_company`, `ai_industry`, `ai_confidence`, `quality_level`

### 6. 采集器基类 (`src/collectors/base.py`)

所有采集器继承 `BaseCollector`，实现 `collect()` 方法，返回 `List[TenderInfo]`。

---

## 必需环境变量

```env
# 数据库
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/tender_service

# 智谱AI（必需）
GLM_API_KEY=xxx

# 钉钉应用
DINGTALK_APP_KEY=xxx
DINGTALK_APP_SECRET=xxx
DINGTALK_SPREADSHEET_BASE_ID=xxx
DINGTALK_SHEET_ID_OR_NAME=招标信息
DINGTALK_OPERATOR_ID=xxx  # 运行 scripts/test_operator_id.py 获取

# 可选服务
TAVILY_API_KEY=xxx         # 智能搜索
DINGTALK_WEBHOOK_URL=xxx   # 群机器人推送
DINGTALK_APPROVAL_WEBHOOK_URL=xxx  # 审批推送
HTTP_PROXY=xxx             # 网络代理
HTTPS_PROXY=xxx
```

---

## 开发指南

### 添加新采集器

```python
from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo

class MyCollector(BaseCollector):
    def __init__(self):
        super().__init__("我的数据源")

    async def collect(self) -> List[TenderInfo]:
        # 使用 httpx 异步请求 + BeautifulSoup 解析
        pass
```

### 使用分析流水线

```python
from src.processors.analysis_pipeline import AnalysisPipeline

pipeline = AnalysisPipeline()
batch_result = await pipeline.process_batch(tenders)
# batch_result["total"], batch_result["passed"], batch_result["level_a"], batch_result["level_b"]
```

### 生成优化建议

```python
from src.services.optimization_suggester import OptimizationSuggester

suggester = OptimizationSuggester()
suggestions = await suggester.generate_suggestions()
report = suggester.format_report(suggestions)
```

### 定时任务

```bash
# Cron 配置示例
0 6,14 * * * cd /path/to/project && python scripts/run_refactored_scheduler.py official >> logs/cron.log 2>&1
0 10,18 * * * cd /path/to/project && python scripts/run_refactored_scheduler.py search >> logs/cron.log 2>&1
0 */6 * * * cd /path/to/project && python scripts/run_refactored_scheduler.py analysis >> logs/cron.log 2>&1
0 */12 * * * cd /path/to/project && python scripts/run_refactored_scheduler.py optimization >> logs/cron.log 2>&1
```

---

## 钉钉集成

### 三渠道推送

| 渠道 | 服务 | 场景 |
|-----|------|------|
| 钉钉群机器人 | `dingtalk_webhook.py` | A级招标实时推送 |
| 钉钉 AI 表格 | `dingtalk.py` + `publisher.py` | 数据存储和展示 |
| 钉钉审批服务 | `dingtalk_approval.py` | B级招标人工审核 |

### 推送分发器 (`src/services/push_dispatcher.py`)

统一管理双渠道推送：
```python
from src.services.push_dispatcher import PushDispatcher

dispatcher = PushDispatcher(
    enable_webhook=True,
    enable_spreadsheet=True
)
await dispatcher.dispatch(tenders)
```

---

## 故障排查

| 问题 | 检查项 |
|-----|-------|
| AI分析失败 | `GLM_API_KEY` 环境变量，API配额 |
| 数据库连接失败 | `pg_isready`，验证 `DATABASE_URL` |
| 钉钉推送失败 | 网络访问 `api.dingtalk.com:443`，检查凭证 |
| 采集失败 | 目标网站可访问性，robots.txt |
| Tavily 问题 | API Key 有效性，配额限制 |
| 反馈同步失败 | 钉钉表格字段名称（有用性、反馈说明） |
| 403 错误 | 运行 `scripts/diagnose_403_complete.py` 诊断 |

---

## 三层防护去重架构

### 架构概览

```
Layer 1: 内存去重 (DeduplicationProcessor)
    ↓
Layer 2: 数据库去重 (source_url_hash + title_hash)
    ↓
Layer 3: 推送去重 (DingTalkRecordChecker)
```

### Layer 1: 内存去重

```python
from src.processors.deduplication import DeduplicationProcessor

processor = DeduplicationProcessor()
unique_tenders = processor.deduplicate(tenders)
stats = processor.get_stats_dict()  # {url_duplicates, title_duplicates, ...}
```

**工具类**:
- `src/utils/url_normalizer.py` - URL 规范化 (SHA256 签名)
- `src/utils/title_similarity.py` - 标题相似度检测 (MD5 签名, 阈值 0.85)

### Layer 2: 数据库去重

数据库表 `tenders` 包含哈希字段：
- `source_url_hash` (SHA256, unique) - URL 哈希
- `title_hash` (MD5, index) - 标题哈希

```bash
# 数据库迁移
python scripts/migrations/add_dedup_hashes.py          # 执行迁移
python scripts/migrations/add_dedup_hashes.py --status  # 查看状态
python scripts/migrations/add_dedup_hashes.py --rollback  # 回滚
```

### Layer 3: 推送去重

```python
from src.services.dingtalk_record_checker import DingTalkRecordChecker

checker = DingTalkRecordChecker(cache_ttl_seconds=1800)
new_records = await checker.filter_new_records(records, url_key="source_url")
```

**注意**: Layer 3 使用 TTL 缓存机制，默认 30 分钟刷新一次钉钉表格记录。

---

## 重要文档

| 文件 | 说明 |
|-----|------|
| `PRD-货代直客招标情报服务.md` | 产品需求文档 |
| `docs/plans/2026-03-23-system-refactor-design.md` | 系统重构设计文档 |
| `docs/plans/2026-03-23-implementation-plan.md` | 实施计划 |
| `docs/ENTERPRISE_COLLECTOR_GUIDE.md` | 企业采集器指南 |
| `CRON_SETUP.md` | 定时任务配置 |
| `docs/WEBHOOK_GUIDE.md` | Webhook 配置 |
| `docs/feedback-user-guide.md` | 反馈系统用户指南 |
