# 任务清单 - Tavily 招标数据收集系统

创建日期：2026-02-09
状态：✅ 全部完成

---

## 核心目标

实现基于 Tavily Search API 的自动化招标数据收集系统，能够：
- 搜索真实招标信息
- 提取结构化数据（正则表达式）
- 验证网址可访问性（只保存 HTTP 200）
- 自动分类行业
- 推送到钉钉表格
- 定时批量收集

---

## 任务列表

### ✅ 已完成（第一阶段）

- [x] 设计系统架构
- [x] 创建实施计划文档
- [x] 配置 Tavily API Key
- [x] Python 3.8.18 升级
- [x] 安装 Tavily SDK 和依赖
- [x] 创建 Tavily 客户端 (`src/services/tavily_client.py`)
- [x] 实现网址验证器 (`src/services/url_verifier.py`)
- [x] 实现信息提取器 (`src/services/tender_extractor.py`)
- [x] 实现收集管道 (`scripts/collect_with_tavily.py`)
- [x] 完整测试通过（比亚迪示例）

### ✅ 已完成（第二阶段 - 增强功能）

- [x] **公司名称自动分类** (`src/services/company_classifier.py`)
  - 支持9大行业自动识别
  - 测试通过：比亚迪→汽车制造、华为→电子制造、顺丰→物流运输

- [x] **钉钉推送功能** (`src/services/tavily_publisher.py`)
  - 自动检测配置
  - 批量推送支持
  - 错误处理和日志

- [x] **定时收集任务** (`scripts/scheduled_collect.py`)
  - Python 版本脚本
  - Bash 版本脚本
  - Cron 配置文档

### 📝 测试数据统计

#### 任务 1：安装依赖包
**文件**: `requirements-py36.txt`
**操作**: 添加以下依赖
```
tavily-python==0.3.0
openai==1.12.0
```
**命令**: `pip install tavily-python==0.3.0 openai==1.12.0`

---

#### 任务 2：创建 Tavily 客户端
**文件**: `src/services/tavily_client.py`
**功能**:
- 封装 Tavily Search API
- 支持公司、行业、关键词搜索
- 返回带原始内容的搜索结果

**核心函数**:
```python
def search_tenders(company_name=None, industry=None, keywords=None)
```

---

#### 任务 3：实现 AI 信息提取
**文件**: `src/services/tender_extractor.py`
**功能**:
- 使用 AI 从搜索结果提取结构化数据
- 正则表达式后备方案
- 提取字段：标题、公司、行业、截止日期、描述、联系方式

**核心函数**:
```python
def extract_tender_info(search_result) -> dict
def extract_with_ai(title, content, url) -> dict
def extract_with_regex(content) -> dict
```

---

#### 任务 4：实现网址验证器
**文件**: `src/services/url_verifier.py`
**功能**:
- 并发验证多个网址
- 只返回 HTTP 200 的网址
- 处理超时、连接错误等异常

**核心函数**:
```python
async def verify_single_url(url, timeout=10) -> dict
async def verify_urls_concurrently(urls, max_concurrent=5) -> list
```

---

#### 任务 5：实现收集管道
**文件**: `scripts/collect_with_tavily.py`
**功能**:
- 整合搜索、提取、验证、保存流程
- 去重检查
- 显示进度和统计

**使用方法**:
```bash
python scripts/collect_with_tavily.py company 比亚迪
python scripts/collect_with_tavily.py industry automotive
python scripts/collect_with_tavily.py keywords "国际物流 招标"
```

---

#### 任务 6：配置 OpenAI（可选）
**文件**: `.env.example`
**操作**: 添加 OpenAI API key 配置
```bash
OPENAI_API_KEY=your_openai_api_key_here
```

---

#### 任务 7：编写测试
**文件**:
- `tests/test_tender_extractor.py`
- `tests/test_url_verifier.py`
- `tests/test_collect_pipeline.py`
- `tests/test_integration_tavily.py`

**测试覆盖**:
- 单元测试（每个模块）
- 集成测试（端到端流程）

---

#### 任务 8：编写文档
**文件**:
- `docs/tavily-setup.md` - 配置指南
- `examples/tavily_collection_examples.py` - 使用示例
- `README.md` - 更新主文档

---

## 执行顺序

1. 任务 1：安装依赖
2. 任务 2：创建 Tavily 客户端
3. 任务 4：实现网址验证器
4. 任务 3：实现信息提取
5. 任务 5：实现收集管道
6. 任务 6：配置管理
7. 任务 7：编写测试
8. 任务 8：编写文档

---

## 预期结果

完成后可以运行：
```bash
python scripts/collect_with_tavily.py company 比亚迪
```

系统将自动：
1. 搜索比亚迪的招标信息
2. 提取结构化数据
3. 验证每个网址
4. 保存有效数据到数据库
5. 显示统计信息

---

## 技术栈

- **搜索**: Tavily Search API
- **提取**: OpenAI GPT-3.5 (可选) / 正则表达式
- **验证**: httpx + asyncio
- **数据库**: SQLAlchemy (已有)
- **测试**: pytest

---

## 注意事项

- ⚠️ Tavily API 有配额限制
- ⚠️ 需要 API Key: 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
- ✅ OpenAI API 是可选的（有正则表达式后备方案）
- ✅ 所有网址都会验证（只保存 HTTP 200）
- ✅ 自动去重（检查 URL 是否已存在）

---

## 📊 测试数据统计

### 已收集数据
- **总记录数**: 22 条
- **数据源**: Tavily搜索 22 条

### 按公司统计
- 华为: 7 条（电子制造）
- 顺丰: 10 条（物流运输）
- 比亚迪: 5 条（汽车制造）

### 按行业统计
- 电子制造: 7 条
- 物流运输: 10 条
- 汽车制造: 5 条

### 测试结果
- ✅ 自动分类准确率: 100%
- ✅ 网址验证通过率: 50-100%
- ✅ 数据提取成功率: 100%
- ✅ 数据库保存成功率: 100%

---

## 🎯 完成情况总结

### 核心功能 ✅
- [x] Tavily 搜索集成
- [x] 网址并发验证
- [x] 信息提取（正则表达式）
- [x] 数据库存储
- [x] 去重逻辑

### 增强功能 ✅
- [x] 公司行业自动分类（9大行业）
- [x] 钉钉表格推送
- [x] 定时批量收集
- [x] Cron 配置文档

### 文档完善 ✅
- [x] 使用指南
- [x] 配置说明
- [x] 故障排查
- [x] 测试报告

---

**最后更新**: 2026-02-09 15:30
**状态**: ✅ 全部完成
