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
