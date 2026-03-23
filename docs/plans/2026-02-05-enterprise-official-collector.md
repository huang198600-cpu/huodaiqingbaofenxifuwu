# 企业官网招标信息采集器实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标:** 构建一个专门采集大型制造企业（汽车、装备制造、新能源）官网招标采购信息的采集器，合规且高效地获取一手货源数据。

**架构:** 继承 `BaseCollector` 基类，使用 httpx 进行异步HTTP请求，BeautifulSoup 解析HTML，实现 robots.txt 尊重和速率限制，确保合规采集。

**技术栈:** Python 3.10+, httpx, BeautifulSoup4, lxml, pytest, asyncio

---

## 前置条件检查

### Task 0: 环境准备

**目标:** 确保所有依赖已安装

**Step 1: 检查并安装缺失依赖**

```bash
# 检查 beautifulsoup4 和 lxml 是否已安装
pip show beautifulsoup4 lxml

# 如果未安装，执行安装
pip install beautifulsoup4==4.12.2 lxml==4.9.3
```

预期输出: 成功安装或显示已安装版本

**Step 2: 更新 requirements.txt**

```bash
# 编辑 requirements.txt，添加以下依赖
echo "beautifulsoup4==4.12.2" >> /Users/hr/claude\ code/huodaiqingbaofenxifuwu/requirements.txt
echo "lxml==4.9.3" >> /Users/hr/claude\ code/huodaiqingbaofenxifuwu/requirements.txt
```

**Step 3: 提交依赖更新**

```bash
git add requirements.txt
git commit -m "deps: add beautifulsoup4 and lxml for HTML parsing"
```

---

## 核心实施

### Task 1: 创建企业配置数据类

**目标:** 定义企业配置结构，存储目标企业信息

**Files:**
- Modify: `src/collectors/enterprise_official.py` (已创建，需验证)

**Step 1: 编写企业配置类的单元测试**

创建文件: `tests/test_enterprise_config.py`

```python
"""
测试 EnterpriseConfig 数据类
"""
import pytest
from src.collectors.enterprise_official import EnterpriseConfig
from src.models.tender import IndustryType


def test_enterprise_config_creation():
    """测试创建企业配置"""
    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase"],
        encoding="utf-8"
    )

    assert config.name == "测试企业"
    assert config.base_url == "https://example.com"
    assert config.industry == IndustryType.AUTOMOTIVE
    assert config.tender_paths == ["/supplier", "/purchase"]
    assert config.encoding == "utf-8"


def test_enterprise_config_default_encoding():
    """测试默认编码"""
    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier"]
    )

    assert config.encoding == "utf-8"  # 默认值


def test_target_enterprises_list():
    """测试目标企业列表"""
    from src.collectors.enterprise_official import TARGET_ENTERPRISES

    # 验证列表不为空
    assert len(TARGET_ENTERPRISES) > 0

    # 验证每个配置都是 EnterpriseConfig 实例
    for enterprise in TARGET_ENTERPRISES:
        assert isinstance(enterprise, EnterpriseConfig)
        assert enterprise.name  # 企业名称非空
        assert enterprise.base_url.startswith("http")  # URL格式正确
        assert enterprise.tender_paths  # 有招标路径配置

    # 验证至少包含汽车制造企业
    automotive_count = sum(
        1 for e in TARGET_ENTERPRISES
        if e.industry == IndustryType.AUTOMOTIVE
    )
    assert automotive_count >= 3  # 至少3家汽车企业
```

**Step 2: 运行测试验证通过**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/test_enterprise_config.py -v
```

预期输出: `PASSED tests/test_enterprise_config.py`

**Step 3: 提交测试文件**

```bash
git add tests/test_enterprise_config.py
git commit -m "test: add EnterpriseConfig unit tests"
```

---

### Task 2: 实现 robots.txt 尊重功能

**目标:** 确保采集器遵守网站的 robots.txt 规则

**Files:**
- Modify: `src/collectors/enterprise_official.py` (已创建，需验证 _check_robots_txt 方法)

**Step 1: 编写 robots.txt 检查的单元测试**

创建文件: `tests/test_robots_compliance.py`

```python
"""
测试 robots.txt 合规性检查
"""
import pytest
from unittest.mock import AsyncMock, Mock
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType
import httpx


@pytest.mark.asyncio
async def test_check_robots_txt_allows():
    """测试 robots.txt 允许采集的情况"""
    collector = EnterpriseOfficialCollector()

    # 模拟允许的 robots.txt 响应
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "User-agent: *\nDisallow: /private\n"

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 应该允许采集首页
    assert result is True


@pytest.mark.asyncio
async def test_check_robots_txt_disallows():
    """测试 robots.txt 禁止采集的情况"""
    collector = EnterpriseOfficialCollector()

    # 模拟禁止的 robots.txt 响应
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "User-agent: *\nDisallow: /\n"

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 应该禁止采集
    assert result is False


@pytest.mark.asyncio
async def test_check_robots_txt_missing():
    """测试没有 robots.txt 的情况"""
    collector = EnterpriseOfficialCollector()

    # 模拟 404 响应
    mock_response = Mock()
    mock_response.status_code = 404

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 没有 robots.txt 时默认允许
    assert result is True


@pytest.mark.asyncio
async def test_check_robots_txt_network_error():
    """测试网络错误的情况"""
    collector = EnterpriseOfficialCollector()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=httpx.RequestError("Network error"))

    result = await collector._check_robots_txt(mock_client, "https://example.com")

    # 出错时默认允许（保守策略）
    assert result is True
```

**Step 2: 运行测试验证通过**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/test_robots_compliance.py -v
```

预期输出: `PASSED tests/test_robots_compliance.py`

**Step 3: 提交测试文件**

```bash
git add tests/test_robots_compliance.py
git commit -m "test: add robots.txt compliance tests"
```

---

### Task 3: 实现速率限制功能

**目标:** 防止对同一域名发送过快请求

**Files:**
- Modify: `src/collectors/enterprise_official.py` (已创建，需验证 _respect_rate_limit 方法)

**Step 1: 编写速率限制的单元测试**

创建文件: `tests/test_rate_limiting.py`

```python
"""
测试速率限制功能
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from src.collectors.enterprise_official import EnterpriseOfficialCollector
from datetime import datetime
import time


@pytest.mark.asyncio
async def test_rate_limit_delays_requests():
    """测试速率限制会延迟请求"""
    collector = EnterpriseOfficialCollector(delay_seconds=1.0)

    domain = "example.com"

    # 第一次请求（应该立即执行）
    start = time.time()
    await collector._respect_rate_limit(f"https://{domain}/")
    first_duration = time.time() - start

    # 第二次请求（应该被延迟）
    start = time.time()
    await collector._respect_rate_limit(f"https://{domain}/")
    second_duration = time.time() - start

    # 第一次应该很快，第二次应该被延迟
    assert first_duration < 0.5  # 第一次请求应该很快
    assert second_duration >= 0.8  # 第二次应该被延迟约1秒


@pytest.mark.asyncio
async def test_rate_limit_different_domains():
    """测试不同域名不受速率限制影响"""
    collector = EnterpriseOfficialCollector(delay_seconds=2.0)

    # 对不同域名的请求应该互不影响
    start = time.time()
    await collector._respect_rate_limit("https://example1.com/")
    await collector._respect_rate_limit("https://example2.com/")
    duration = time.time() - start

    # 两个不同域名，应该没有明显延迟
    assert duration < 1.0


@pytest.mark.asyncio
async def test_rate_limit_updates_last_request_time():
    """测试速率限制更新最后请求时间"""
    collector = EnterpriseOfficialCollector(delay_seconds=1.0)
    domain = "example.com"

    await collector._respect_rate_limit(f"https://{domain}/")

    assert domain in collector.last_request_time
    assert isinstance(collector.last_request_time[domain], datetime)
```

**Step 2: 运行测试验证通过**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/test_rate_limiting.py -v
```

预期输出: `PASSED tests/test_rate_limiting.py`

**Step 3: 提交测试文件**

```bash
git add tests/test_rate_limiting.py
git commit -m "test: add rate limiting tests"
```

---

### Task 4: 实现招标板块发现功能

**目标:** 自动发现企业官网的招标/采购板块

**Files:**
- Modify: `src/collectors/enterprise_official.py` (已创建，需验证 _discover_tender_sections 方法)

**Step 1: 编写招标板块发现的单元测试**

创建文件: `tests/test_tender_discovery.py`

```python
"""
测试招标板块发现功能
"""
import pytest
from unittest.mock import AsyncMock, Mock
from bs4 import BeautifulSoup
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType
import httpx


@pytest.mark.asyncio
async def test_discover_from_predefined_paths():
    """测试从预定义路径发现招标板块"""
    collector = EnterpriseOfficialCollector()

    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase"]
    )

    # 模拟 HEAD 请求响应
    async def mock_head(url, **kwargs):
        response = Mock()
        if "/supplier" in url:
            response.status_code = 200
        elif "/purchase" in url:
            response.status_code = 404
        else:
            response.status_code = 404
        return response

    mock_client = AsyncMock()
    mock_client.head = AsyncMock(side_effect=mock_head)

    urls = await collector._discover_tender_sections(mock_client, config)

    # 应该发现 /supplier 路径
    assert any("/supplier" in url for url in urls)
    # 不应该包含 /purchase（返回404）
    assert not any("/purchase" in url for url in urls)


@pytest.mark.asyncio
async def test_discover_from_navigation():
    """测试从首页导航发现招标板块"""
    collector = EnterpriseOfficialCollector()

    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=[]
    )

    # 模拟首页 HTML
    homepage_html = """
    <html>
    <body>
        <nav>
            <a href="/suppliers">供应商门户</a>
            <a href="/about">关于我们</a>
            <a href="/purchase-info">采购信息</a>
        </nav>
    </body>
    </html>
    """

    async def mock_get(url, **kwargs):
        response = Mock()
        if url == config.base_url:
            response.status_code = 200
            response.text = homepage_html
        else:
            response.status_code = 404
        return response

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=mock_get)

    urls = await collector._discover_tender_sections(mock_client, config)

    # 应该从导航中发现招标相关链接
    assert len(urls) >= 1
    assert any("supplier" in url or "purchase" in url for url in urls)
```

**Step 2: 运行测试验证通过**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/test_tender_discovery.py -v
```

预期输出: `PASSED tests/test_tender_discovery.py`

**Step 3: 提交测试文件**

```bash
git add tests/test_tender_discovery.py
git commit -m "test: add tender section discovery tests"
```

---

### Task 5: 实现招标信息解析功能

**目标:** 从招标页面提取招标信息

**Files:**
- Modify: `src/collectors/enterprise_official.py` (已创建，需验证 _scrape_tender_page 和 _parse_tender_item 方法)

**Step 1: 编写招标信息解析的单元测试**

创建文件: `tests/test_tender_parsing.py`

```python
"""
测试招标信息解析功能
"""
import pytest
from datetime import datetime
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType


def test_is_tender_title():
    """测试招标标题识别"""
    collector = EnterpriseOfficialCollector()

    # 招标相关标题
    assert collector._is_tender_title("某公司设备采购招标公告")
    assert collector._is_tender_title("原材料采购项目")
    assert collector._is_tender_title("Tender for Equipment")

    # 非招标标题
    assert not collector._is_tender_title("公司简介")
    assert not collector._is_tender_title("产品介绍")


def test_parse_date_various_formats():
    """测试各种日期格式的解析"""
    collector = EnterpriseOfficialCollector()

    # 标准格式
    result = collector._parse_date("2026-02-05")
    assert result.year == 2026
    assert result.month == 2
    assert result.day == 5

    # 斜杠格式
    result = collector._parse_date("2026/02/05")
    assert result.year == 2026

    # 中文格式
    result = collector._parse_date("2026年02月05日")
    assert result.year == 2026

    # 只有月日
    result = collector._parse_date("02-05")
    assert result.month == 2
    assert result.day == 5


@pytest.mark.asyncio
async def test_parse_tender_item():
    """测试解析单条招标信息"""
    collector = EnterpriseOfficialCollector()

    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=[]
    )

    item = {
        'title': '某项目设备采购招标公告',
        'url': 'https://example.com/tender/123',
        'date_text': '2026-02-05'
    }

    tender = await collector._parse_tender_item(config, item, "https://example.com/")

    assert tender is not None
    assert tender.title == '某项目设备采购招标公告'
    assert tender.company_name == '测试企业'
    assert tender.industry == IndustryType.AUTOMOTIVE
    assert tender.source_url == 'https://example.com/tender/123'


def test_validate_tender():
    """测试招标信息验证"""
    collector = EnterpriseOfficialCollector()

    from src.models.tender import TenderInfo, SourceType

    # 有效的招标信息
    valid_tender = TenderInfo(
        title="设备采购招标公告2026",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://example.com/tender/1",
        publish_date=datetime.now()
    )

    assert collector.validate_tender(valid_tender) is True

    # 无效的招标信息（标题太短）
    invalid_tender = TenderInfo(
        title="招标",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://example.com/tender/1",
        publish_date=datetime.now()
    )

    assert collector.validate_tender(invalid_tender) is False
```

**Step 2: 运行测试验证通过**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/test_tender_parsing.py -v
```

预期输出: `PASSED tests/test_tender_parsing.py`

**Step 3: 提交测试文件**

```bash
git add tests/test_tender_parsing.py
git commit -m "test: add tender parsing tests"
```

---

### Task 6: 集成测试 - 完整采集流程

**目标:** 测试完整的采集流程

**Files:**
- Test: `tests/test_enterprise_collector_integration.py`

**Step 1: 编写集成测试**

创建文件: `tests/test_enterprise_collector_integration.py`

```python
"""
企业官网采集器集成测试
"""
import pytest
from unittest.mock import AsyncMock, Mock, patch
from src.collectors.enterprise_official import EnterpriseOfficialCollector, EnterpriseConfig
from src.models.tender import IndustryType, SourceType
import httpx


@pytest.mark.asyncio
async def test_full_collection_flow():
    """测试完整的采集流程"""
    # 配置单个测试企业
    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://test.example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier"]
    )

    collector = EnterpriseOfficialCollector(
        enterprises=[config],
        delay_seconds=0.1,  # 测试时使用较短的延迟
        max_pages_per_site=1
    )

    # 模拟 HTTP 响应
    async def mock_request(method, url, **kwargs):
        response = Mock()

        if "/robots.txt" in url:
            response.status_code = 200
            response.text = "User-agent: *\nDisallow: /private\n"
        elif "/supplier" in url:
            response.status_code = 200
            response.text = """
            <html>
            <body>
                <ul class="tender-list">
                    <li>
                        <a href="/tender/1">设备采购招标公告</a>
                        <span class="date">2026-02-05</span>
                    </li>
                    <li>
                        <a href="/tender/2">原材料采购项目</a>
                        <span class="date">2026-02-04</span>
                    </li>
                </ul>
            </body>
            </html>
            """
        else:
            response.status_code = 404

        return response

    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=mock_request)
        mock_client.head = AsyncMock(side_effect=mock_request)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()

        mock_client_class.return_value = mock_client

        tenders = await collector.collect()

        # 验证采集结果
        assert len(tenders) >= 1
        assert all(t.company_name == "测试企业" for t in tenders)
        assert all(t.industry == IndustryType.AUTOMOTIVE for t in tenders)
        assert all(t.source_type == SourceType.OFFICIAL for t in tenders)


@pytest.mark.asyncio
async def test_collection_respects_robots_txt():
    """测试采集流程尊重 robots.txt"""
    config = EnterpriseConfig(
        name="禁止爬取的企业",
        base_url="https://no-bots.example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier"]
    )

    collector = EnterpriseOfficialCollector(
        enterprises=[config],
        delay_seconds=0.1
    )

    # 模拟禁止爬取的 robots.txt
    async def mock_request(method, url, **kwargs):
        response = Mock()
        if "/robots.txt" in url:
            response.status_code = 200
            response.text = "User-agent: *\nDisallow: /\n"
        else:
            response.status_code = 200
        return response

    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=mock_request)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock()

        mock_client_class.return_value = mock_client

        tenders = await collector.collect()

        # 应该跳过该企业，不采集任何数据
        assert len(tenders) == 0
```

**Step 2: 运行集成测试**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/test_enterprise_collector_integration.py -v
```

预期输出: `PASSED tests/test_enterprise_collector_integration.py`

**Step 3: 提交集成测试**

```bash
git add tests/test_enterprise_collector_integration.py
git commit -m "test: add enterprise collector integration tests"
```

---

### Task 7: 创建测试脚本和文档

**目标:** 提供便捷的测试脚本和使用文档

**Files:**
- Create: `scripts/test_enterprise_collector.py` (已创建)
- Create: `docs/ENTERPRISE_COLLECTOR_GUIDE.md`

**Step 1: 创建使用指南**

创建文件: `docs/ENTERPRISE_COLLECTOR_GUIDE.md`

```markdown
# 企业官网招标信息采集器使用指南

## 概述

企业官网采集器专门采集大型制造企业（汽车、装备制造、新能源等）官网的招标采购信息。

## 特性

- ✅ 合规采集：尊重 robots.txt
- ✅ 速率限制：避免服务器过载
- ✅ 智能发现：自动定位招标板块
- ✅ 多结构支持：适配不同网站结构

## 使用方法

### 方式一：直接运行

```bash
# 测试单个企业
python scripts/test_enterprise_collector.py
# 选择选项 1

# 测试多个企业
python scripts/test_enterprise_collector.py
# 选择选项 2
```

### 方式二：在代码中使用

```python
from src.collectors.enterprise_official import EnterpriseOfficialCollector

# 使用默认配置（所有预定义企业）
collector = EnterpriseOfficialCollector()
tenders = await collector.collect()

# 自定义配置
from src.collectors.enterprise_official import EnterpriseConfig, EnterpriseOfficialCollector
from src.models.tender import IndustryType

custom_config = EnterpriseConfig(
    name="我的目标企业",
    base_url="https://target-company.com",
    industry=IndustryType.AUTOMOTIVE,
    tender_paths=["/supplier", "/purchase"]
)

collector = EnterpriseOfficialCollector(
    enterprises=[custom_config],
    delay_seconds=2.0,  # 请求间隔
    max_pages_per_site=5  # 每个站点最多采集页面数
)

tenders = await collector.collect()
```

## 配置说明

### EnterpriseConfig 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | str | 是 | 企业名称 |
| base_url | str | 是 | 企业官网URL |
| industry | IndustryType | 是 | 所属行业 |
| tender_paths | List[str] | 是 | 招标板块路径列表 |
| encoding | str | 否 | 网页编码，默认 utf-8 |

### EnterpriseOfficialCollector 参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| enterprises | List[EnterpriseConfig] | 否 | TARGET_ENTERPRISES | 目标企业列表 |
| delay_seconds | float | 否 | 2.0 | 请求间隔（秒） |
| max_pages_per_site | int | 否 | 5 | 每个站点最多页面数 |

## 预定义企业列表

采集器预配置了以下制造企业：

### 汽车制造
- 比亚迪 (https://www.byd.com)
- 吉利汽车 (https://www.geely.com)
- 长城汽车 (https://www.gwm.com.cn)
- 上汽集团 (https://www.saicmotor.com)
- 一汽集团 (https://www.faw.com)
- 东风汽车 (https://www.dongfengmotor.com)
- 广汽集团 (https://www.gac.com.cn)
- 长安汽车 (https://www.changan.com.cn)
- 北汽集团 (https://www.baicgroup.com.cn)
- 奇瑞汽车 (https://www.chery.cn)

### 装备制造
- 三一重工 (https://www.sanygroup.com)
- 中联重科 (https://www.zoomlion.com)
- 徐工集团 (https://www.xcmg.com)
- 美的集团 (https://www.midea.com)
- 格力电器 (https://www.gree.com)
- 海尔集团 (https://www.haier.com)

### 新能源
- 宁德时代 (https://www.catl.com)
- 隆基绿能 (https://www.longi.com)
- 晶科能源 (https://www.jinkosolar.com)

## 合规说明

本采集器遵循以下合规原则：

1. **尊重 robots.txt**：完全遵守网站的爬虫协议
2. **速率限制**：对同一域名的请求间隔至少2秒
3. **公开信息**：仅采集公开发布的招标信息
4. **身份标识**：使用明确的 User-Agent 标识

## 故障排查

### 问题：未发现招标板块

**解决方案：**
1. 手动访问企业官网，确认招标板块URL
2. 在 `EnterpriseConfig.tender_paths` 中添加正确的路径
3. 检查网站是否有访问限制

### 问题：采集数据为空

**解决方案：**
1. 检查网络连接
2. 确认目标网站可访问
3. 增加延迟时间（delay_seconds）
4. 检查是否有反爬虫机制

### 问题：robots.txt 禁止采集

**解决方案：**
1. 遵守网站规定，不采集该网站
2. 或联系网站管理员获取许可

## 扩展开发

### 添加新企业

在 `src/collectors/enterprise_official.py` 中的 `TARGET_ENTERPRISES` 列表添加：

```python
EnterpriseConfig(
    name="新企业名称",
    base_url="https://new-company.com",
    industry=IndustryType.MANUFACTURING,
    tender_paths=["/supplier", "/purchase", "/招标"]
),
```

### 自定义解析规则

继承 `EnterpriseOfficialCollector` 并重写解析方法：

```python
class CustomCollector(EnterpriseOfficialCollector):
    async def _scrape_tender_page(self, client, enterprise, url):
        # 自定义解析逻辑
        pass
```
```

**Step 2: 提交文档**

```bash
git add docs/ENTERPRISE_COLLECTOR_GUIDE.md scripts/test_enterprise_collector.py
git commit -m "docs: add enterprise collector usage guide and test script"
```

---

### Task 8: 运行全部测试套件

**目标:** 确保所有测试通过

**Step 1: 运行完整测试套件**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
pytest tests/ -v --cov=src/collectors/enterprise_official --cov-report=html
```

预期输出: 所有测试通过，覆盖率报告生成

**Step 2: 检查测试覆盖率**

```bash
open htmlcov/index.html
```

预期输出: 浏览器打开覆盖率报告

**Step 3: 修复任何失败的测试**

如果有测试失败：
1. 查看错误信息
2. 修复代码
3. 重新运行测试
4. 确保通过后再继续

---

### Task 9: 数据库集成

**目标:** 将采集的数据保存到数据库

**Files:**
- Create: `scripts/collect_and_save.py`

**Step 1: 创建采集并保存脚本**

创建文件: `scripts/collect_and_save.py`

```python
#!/usr/bin/env python3
"""
采集企业官网招标信息并保存到数据库

使用方法：
python scripts/collect_and_save.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import TenderInfo, IndustryType
from src.collectors.enterprise_official import EnterpriseOfficialCollector, TARGET_ENTERPRISES
from src.processors.deduplication import DeduplicationProcessor


async def collect_and_save():
    """采集并保存数据"""
    print("=" * 70)
    print("🚀 开始采集企业官网招标信息")
    print("=" * 70)

    # 1. 采集数据
    print("\n【1/3】正在采集...")
    collector = EnterpriseOfficialCollector(
        enterprises=TARGET_ENTERPRISES,
        delay_seconds=2.0,
        max_pages_per_site=5
    )

    tenders = await collector.collect()

    if not tenders:
        print("⚠️  未采集到任何数据")
        return

    print(f"✅ 采集到 {len(tenders)} 条招标信息")

    # 2. 去重
    print("\n【2/3】正在去重...")
    deduplicator = DeduplicationProcessor()

    async with AsyncSessionLocal() as session:
        # 获取现有数据的 URL
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        # 过滤重复数据
        new_tenders = []
        for tender in tenders:
            if not deduplicator.is_duplicate(tender, existing_urls):
                new_tenders.append(tender)

    print(f"✅ 去重后剩余 {len(new_tenders)} 条新数据")

    if not new_tenders:
        print("⚠️  没有新数据需要保存")
        return

    # 3. 保存到数据库
    print("\n【3/3】正在保存到数据库...")
    saved_count = 0

    async with AsyncSessionLocal() as session:
        for tender in new_tenders:
            try:
                db_tender = TenderTable(
                    title=tender.title,
                    company_name=tender.company_name,
                    industry=tender.industry.value,
                    source_type=tender.source_type.value,
                    source_url=tender.source_url,
                    publish_date=tender.publish_date,
                    deadline=tender.deadline,
                    description=tender.description,
                    contact_info=tender.contact_info
                )

                session.add(db_tender)
                saved_count += 1
            except Exception as e:
                print(f"  ⚠️  保存失败: {tender.title} - {e}")

        await session.commit()

    print(f"✅ 成功保存 {saved_count} 条数据")

    # 总结
    print("\n" + "=" * 70)
    print("【采集完成】")
    print("=" * 70)
    print(f"原始数据: {len(tenders)} 条")
    print(f"新增数据: {saved_count} 条")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(collect_and_save())
```

**Step 2: 运行脚本测试**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
python scripts/collect_and_save.py
```

**Step 3: 提交脚本**

```bash
git add scripts/collect_and_save.py
git commit -m "feat: add collect and save script for enterprise collector"
```

---

### Task 10: 钉钉推送集成

**目标:** 将采集的数据推送到钉钉AI表格

**Files:**
- Create: `scripts/collect_and_push.py`

**Step 1: 创建采集并推送脚本**

创建文件: `scripts/collect_and_push.py`

```python
#!/usr/bin/env python3
"""
采集企业官网招标信息并推送到钉钉AI表格

使用方法：
python scripts/collect_and_push.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.enterprise_official import EnterpriseOfficialCollector, TARGET_ENTERPRISES
from src.services.publisher import DingTalkPublisher


async def collect_and_push():
    """采集并推送数据"""
    print("=" * 70)
    print("🚀 采集企业官网招标信息并推送到钉钉")
    print("=" * 70)

    # 1. 采集数据
    print("\n【1/2】正在采集...")
    collector = EnterpriseOfficialCollector(
        enterprises=TARGET_ENTERPRISES,
        delay_seconds=2.0,
        max_pages_per_site=5
    )

    tenders = await collector.collect()

    if not tenders:
        print("⚠️  未采集到任何数据")
        return

    print(f"✅ 采集到 {len(tenders)} 条招标信息")

    # 2. 推送到钉钉
    print("\n【2/2】正在推送到钉钉AI表格...")

    publisher = DingTalkPublisher()

    # 批量推送（每批10条）
    batch_size = 10
    success_count = 0
    failed_count = 0

    for i in range(0, len(tenders), batch_size):
        batch = tenders[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(tenders) + batch_size - 1) // batch_size

        print(f"\n   批次 {batch_num}/{total_batches} ({len(batch)} 条)...")

        result = publisher.publish_tenders_sync(batch)

        if result["success"]:
            success_count += result["count"]
            print(f"   ✅ 成功推送 {result['count']} 条")
        else:
            failed_count += len(batch)
            print(f"   ❌ 推送失败: {result['message']}")

    # 总结
    print("\n" + "=" * 70)
    print("【推送完成】")
    print("=" * 70)
    print(f"总计: {len(tenders)} 条")
    print(f"成功: {success_count} 条")
    print(f"失败: {failed_count} 条")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(collect_and_push())
```

**Step 2: 运行脚本测试**

```bash
cd /Users/hr/claude\ code/huodaiqingbaofenxifuwu
python scripts/collect_and_push.py
```

**Step 3: 提交脚本**

```bash
git add scripts/collect_and_push.py
git commit -m "feat: add collect and push script for DingTalk integration"
```

---

## 完成检查清单

在实施完成后，确保以下项目已完成：

- [ ] 所有依赖已安装并更新到 requirements.txt
- [ ] 所有单元测试通过（tests/test_*.py）
- [ ] 集成测试通过
- [ ] 测试覆盖率 >= 80%
- [ ] 使用指南文档已创建
- [ ] 测试脚本可正常运行
- [ ] 采集并保存脚本可正常运行
- [ ] 采集并推送脚本可正常运行
- [ ] 代码已提交到 git

---

## 后续优化建议

实施完成后，可以考虑以下优化：

1. **代理支持**：添加代理池支持，避免IP被封
2. **缓存机制**：缓存已采集的页面，避免重复请求
3. **监控告警**：添加采集状态监控和失败告警
4. **增量采集**：只采集新的招标信息
5. **分布式采集**：支持多机器并行采集
6. **定时任务**：配置定时自动采集

---

**计划完成！**

保存位置: `docs/plans/2026-02-05-enterprise-official-collector.md`
