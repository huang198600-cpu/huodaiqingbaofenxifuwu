# 货代直客招标情报服务

> 帮助货代公司直接对接有出口需求的企业，获取一手货源机会的自动化数据采集与推送服务。

## 🎯 项目概述

本服务专门为货代公司设计，通过自动化采集大型制造企业官网的招标采购信息，智能过滤货代同行信息，并将有价值的一手货源信息推送到钉钉AI表格，帮助货代公司直接对接有出口需求的制造企业。

### 核心功能

- **企业官网采集** - 专门采集大型制造企业（汽车、装备制造、新能源等）官网的招标采购信息
- **智能过滤** - 自动过滤货代同行信息，只保留直客招标信息
- **合规采集** - 尊重 robots.txt，实现速率限制，确保合规采集
- **数据去重** - 自动去重，避免重复数据
- **钉钉推送** - 自动推送到钉钉AI表格，方便团队协作
- **RESTful API** - 提供 API 接口，方便集成其他系统

## ✨ 功能特性

### 数据采集

- ✅ **企业官网采集器** - 专门采集大型制造企业官网招标信息
  - 预配置19家制造企业（汽车、装备制造、新能源）
  - 自动发现招标/采购板块
  - 支持多种页面结构解析
  - 合规采集（尊重 robots.txt，速率限制）

- ✅ **多数据源支持** - 支持扩展其他数据源
  - 人工录入
  - 第三方平台采集（采招网等）

### 数据处理

- ✅ **智能过滤** - 自动过滤货代同行信息
  - 基于关键词过滤
  - 基于行业分类过滤
  - 可自定义过滤规则

- ✅ **数据去重** - 基于 URL 和标题自动去重
- ✅ **数据增强** - 提取联系方式、行业分类等

### 数据推送

- ✅ **钉钉AI表格** - 自动推送招标信息到钉钉AI表格
  - 批量推送
  - 字段映射
  - 错误处理和重试

## 🚀 快速开始

### 环境要求

- Python 3.10+
- PostgreSQL 12+
- 钉钉企业账号（用于AI表格）

### 安装步骤

#### 1. 克隆项目

```bash
git clone <repository-url>
cd huodaiqingbaofenxifuwu
```

#### 2. 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器（用于其他采集器）
playwright install
```

#### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置以下内容：

```env
# 数据库连接
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/tender_service

# 钉钉应用凭证
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret

# 钉钉AI表格配置
DINGTALK_SPREADSHEET_BASE_ID=your_spreadsheet_base_id
DINGTALK_SHEET_ID_OR_NAME=招标信息
DINGTALK_OPERATOR_ID=your_user_unionid

# API服务配置
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=True
```

#### 4. 初始化数据库

```bash
python scripts/init_db.py
```

#### 5. 启动服务

```bash
# 启动 API 服务
python src/main.py
```

服务将在 `http://localhost:8000` 启动。

#### 6. 测试API

```bash
# 测试 API 端点
./scripts/test_endpoints.sh

# 或使用 curl
curl http://localhost:8000/api/tenders
```

## 📖 使用指南

### 企业官网采集器

#### 测试采集器

```bash
# 测试单个企业采集
python scripts/test_single_enterprise.py

# 测试多个企业采集
python scripts/test_all_enterprises.py
```

#### 并行代理采集

使用多个并发代理同时采集多个企业，大幅提升效率：

```bash
# 测试并行代理采集器
python scripts/test_parallel_agents.py
```

**特性：**
- 4个并发代理同时工作
- 自动分配企业到不同代理
- 故障隔离，单个失败不影响其他
- 实时进度报告

**性能对比：**
| 模式 | 19家企业 | 耗时 |
|------|----------|------|
| 串行采集 | 19家 | ~380秒 |
| 并行采集（4代理） | 19家 | ~100秒 |

### 多源智能采集系统

结合企业官网和招标平台，实现更全面的数据采集：

```bash
# 多源采集（官网 + 招标平台）
python scripts/test_multi_source.py --mode simple

# 采集并推送到钉钉
python scripts/collect_and_push_multi.py

# 仅查看采集结果（不推送）
python scripts/collect_and_push_multi.py --dry-run
```

**支持的数据源：**
- ✅ 企业官网（19家制造企业）
- ✅ 招标平台（采招网、中国招标网）
- 🔄 新闻公告（开发中）

**采集效果：**
| 数据源 | 数据量 | 耗时 | 效率 |
|--------|--------|------|------|
| 招标平台 | ~19条 | 20秒 | 0.93条/秒 |
| 企业官网 | ~7条 | 145秒 | 0.05条/秒 |
| **合计** | **~26条** | **~165秒** | **0.16条/秒** |

**自动去重：**
- 原始数据：26条
- 去重后：17条
- 去重率：35%

### Playwright动态采集

对于需要JavaScript渲染的网站，使用Playwright采集器：

```bash
# 测试Playwright采集器
python scripts/test_playwright.py --mode single

# 多页面采集
python scripts/test_playwright.py --mode multiple

# 带截图调试（可见浏览器）
python scripts/test_playwright.py --mode screenshot
```

**适用场景：**
- 动态加载内容的网站
- 需要交互才能显示的内容
- 反爬虫机制较强的网站

### 自定义配置

#### 企业官网采集

```python
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType

# 自定义企业配置
custom_config = EnterpriseConfig(
    name="目标企业",
    base_url="https://company.com",
    industry=IndustryType.AUTOMOTIVE,
    tender_paths=["/supplier", "/purchase"]
)

# 创建采集器
collector = EnterpriseOfficialCollector(
    enterprises=[custom_config],
    delay_seconds=2.0,  # 请求间隔（秒）
    max_pages_per_site=5  # 每个站点最多页面数
)

# 执行采集
tenders = await collector.collect()
```

#### 多源采集

```python
from src.collectors.multi_source_collector import (
    MultiSourceCollector,
    CollectionConfig
)

# 配置采集参数
config = CollectionConfig(
    max_concurrent_sources=3,      # 最大并发数
    request_timeout=30.0,           # 请求超时
    enable_enterprise_official=True,  # 启用官网采集
    enable_bid_platforms=True,        # 启用招标平台
)

# 创建采集器
collector = MultiSourceCollector(config)

# 执行采集
tenders = await collector.collect(
    progress_callback=lambda name, count, status: print(
        f"{name}: {status} - {count}条"
    )
)
```

### API 接口

启动服务后访问 `http://localhost:8000/docs` 查看完整 API 文档。

主要接口：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/tenders` | 获取招标信息列表 |
| GET | `/api/tenders/{id}` | 获取单条招标信息 |
| GET | `/api/tenders/stats` | 获取统计数据 |
| GET | `/api/tenders/filter` | 按条件筛选招标信息 |

## 🏗️ 技术栈

### 后端框架
- **FastAPI** - 现代化的 Python Web 框架
- **SQLAlchemy** - ORM 框架
- **asyncpg** - 异步 PostgreSQL 驱动
- **Pydantic** - 数据验证

### 数据采集
- **httpx** - 异步 HTTP 客户端
- **BeautifulSoup4** - HTML 解析
- **lxml** - XML/HTML 解析器
- **Playwright** - 浏览器自动化（用于其他采集器）

### 数据存储
- **PostgreSQL** - 关系型数据库
- **Alembic** - 数据库迁移工具

### 第三方集成
- **钉钉AI表格 SDK** - 阿里云官方SDK

### 测试
- **pytest** - 测试框架
- **pytest-asyncio** - 异步测试支持
- **pytest-cov** - 代码覆盖率

## 📁 项目结构

```
huodaiqingbaofenxifuwu/
├── src/
│   ├── api/                    # API 路由
│   │   └── tenders.py          # 招标信息接口
│   ├── collectors/             # 数据采集器
│   │   ├── base.py             # 采集器基类
│   │   ├── manual.py           # 人工采集器
│   │   ├── bidcenter.py        # 采招网采集器
│   │   ├── enterprise_official.py  # 企业官网采集器
│   │   ├── parallel_agents.py  # 并行代理调度器
│   │   ├── multi_source_collector.py  # 多源智能采集系统
│   │   └── playwright_collector.py  # Playwright动态采集器
│   ├── models/                 # 数据模型
│   │   ├── tender.py           # 业务模型（Pydantic）
│   │   └── database.py         # 数据库模型（SQLAlchemy）
│   ├── processors/             # 数据处理
│   │   ├── filters.py          # 关键词过滤器
│   │   ├── deduplication.py    # 去重处理器
│   │   └── pipeline.py         # 处理管道
│   ├── services/               # 业务服务
│   │   ├── dingtalk.py         # 钉钉AI表格客户端
│   │   └── publisher.py        # 数据推送服务
│   ├── database.py             # 数据库连接
│   ├── config.py               # 配置管理
│   └── main.py                 # FastAPI 应用入口
├── tests/                      # 测试文件
│   ├── test_enterprise_config.py
│   ├── test_robots_compliance.py
│   ├── test_rate_limiting.py
│   ├── test_tender_discovery.py
│   ├── test_tender_parsing.py
│   └── test_enterprise_collector_integration.py
├── scripts/                   # 脚本文件
│   ├── init_db.py             # 初始化数据库
│   ├── collect_sample_byd.py  # 导入示例数据
│   ├── test_single_enterprise.py  # 测试单个企业采集
│   ├── test_all_enterprises.py  # 测试所有企业采集
│   ├── test_parallel_agents.py  # 测试并行代理采集
│   ├── test_multi_source.py  # 测试多源采集系统
│   ├── test_playwright.py  # 测试Playwright动态采集
│   ├── collect_and_save.py  # 采集并保存到数据库
│   ├── collect_and_push.py  # 采集并推送到钉钉
│   ├── collect_and_push_multi.py  # 多源采集并推送
│   └── debug_website.py  # 网站结构调试工具
├── docs/                      # 文档
│   └── ENTERPRISE_COLLECTOR_GUIDE.md  # 企业采集器使用指南
├── .env.example               # 环境变量示例
├── requirements.txt           # Python 依赖
├── README.md                  # 项目说明
└── CLAUDE.md                   # Claude Code 项目指南
```

## 🔧 配置说明

### 钉钉配置

1. **获取应用凭证**
   - 访问 [钉钉开放平台](https://open.dingtalk.com/)
   - 创建企业内部应用
   - 获取 AppKey 和 AppSecret

2. **获取AI表格ID**
   - 打开钉钉AI表格
   - 从URL中获取 `baseId` 和 `sheetId`

3. **获取操作人ID**
   - 运行 `python scripts/test_operator_id.py` 获取用户 unionId

### 预定义企业列表

采集器预配置了以下制造企业：

**汽车制造**：比亚迪、吉利、长城、上汽、一汽、东风、广汽、长安、北汽、奇瑞

**装备制造**：三一重工、中联重科、徐工、美的、格力、海尔

**新能源**：宁德时代、隆基绿能、晶科能源

添加新企业，请编辑 `src/collectors/enterprise_official.py` 中的 `TARGET_ENTERPRISES` 列表。

## 🧪 开发指南

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_enterprise_config.py -v

# 运行测试并生成覆盖率报告
pytest --cov=src --cov-report=html
```

### 添加新采集器

1. 继承 `BaseCollector` 基类
2. 实现 `collect()` 方法
3. 返回 `List[TenderInfo]`

```python
from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo

class MyCollector(BaseCollector):
    def __init__(self):
        super().__init__("我的数据源")

    async def collect(self) -> List[TenderInfo]:
        # 实现采集逻辑
        pass
```

### 添加新的过滤规则

编辑 `src/processors/filters.py` 中的 `COMPETITOR_KEYWORDS` 列表。

## 📋 合规说明

本服务遵循以下合规原则：

1. **尊重 robots.txt** - 完全遵守网站的爬虫协议
2. **速率限制** - 对同一域名的请求间隔至少2秒
3. **公开信息** - 仅采集公开发布的招标信息
4. **身份标识** - 使用明确的 User-Agent 标识

## 🤝 贡献

欢迎提交 Issue 和 Pull Request。

## 📄 许可证

MIT License
