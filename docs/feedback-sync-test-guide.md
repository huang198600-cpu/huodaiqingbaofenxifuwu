# 反馈同步功能测试指南

## 概述

反馈同步功能将从钉钉 AI 表格中读取用户反馈，并更新到本地数据库。

## 测试前准备

### 1. 环境变量配置

确保 `.env` 文件中包含以下配置：

```env
# 钉钉相关配置
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_SPREADSHEET_BASE_ID=your_base_id
DINGTALK_SHEET_ID_OR_NAME=招标信息

# 数据库配置
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/tender_service
```

### 2. 钉钉表格字段要求

确保钉钉 AI 表格包含以下字段：

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| 标题 | 文本 | 是 | 招标信息标题 |
| 链接 | 超链接 | 是 | 来源 URL（**注意：不是"来源URL"**） |
| 有用性 | 单选 | 是 | 有用/无用 |
| 反馈时间 | 日期 | 否 | Unix 时间戳或日期格式 |
| 反馈说明 | 文本 | 否 | 可选的反馈原因 |

## 测试步骤

### 步骤 1: 准备测试数据

在钉钉 AI 表格中手动添加几条测试数据：

1. 添加一条"有用"的反馈
2. 添加一条"无用"的反馈
3. 添加一条没有"反馈时间"的记录（会使用当前时间）
4. 确保至少有一条记录的"链接"字段在数据库中存在

### 步骤 2: 运行反馈同步脚本

```bash
python scripts/sync_feedback.py
```

### 步骤 3: 验证结果

#### 方法 1: 运行单元测试

```bash
# 运行所有反馈相关测试
pytest tests/test_feedback_reader.py tests/test_sync_feedback.py -v

# 运行完整测试套件
pytest tests/ -v
```

#### 方法 2: 检查数据库

```bash
python -c "
import asyncio
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select

async def check_feedback():
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.feedback_time.isnot(None))
        result = await session.execute(stmt)
        tenders = result.scalars().all()

        print(f'找到 {len(tenders)} 条有反馈的记录:')
        for t in tenders:
            print(f'  - {t.title}: {t.is_useful} ({t.feedback_reason or \"无原因\"})')

asyncio.run(check_feedback())
"
```

## 功能验证点

### 1. 时间过滤验证

- ✅ 新功能从数据库中最新的反馈时间开始同步
- ✅ 如果没有反馈记录，从今天 00:00:00 开始
- ✅ 只同步新于起始时间的反馈

### 2. 字段映射验证

- ✅ "链接"字段正确映射（不是"来源URL"）
- ✅ "有用性"字段正确识别"有用"和"无用"
- ✅ 支持多种时间格式（Unix 时间戳、字符串）
- ✅ 缺失的反馈时间使用当前时间

### 3. 数据更新验证

- ✅ 找到匹配的 URL 时更新 `is_useful` 和 `feedback_reason`
- ✅ 找到匹配的 URL 时更新 `feedback_time`
- ✅ 找不到匹配 URL 时跳过（记录到日志）

## 常见问题排查

### 问题: 没有同步任何数据

**检查项:**
1. 钉钉表格中是否有"有用性"字段的值为"有用"或"无用"
2. 钉钉表格中的"链接"字段是否在数据库中存在
3. 反馈时间是否在同步时间范围内

### 问题: 找不到匹配的记录

**检查项:**
1. 钉钉表格的"链接"字段值是否正确
2. 数据库中 `source_url` 字段是否匹配
3. 运行日志中是否有 "Skipping record: unknown URL" 信息

### 问题: 时间过滤不正确

**检查项:**
1. 查看 `get_last_feedback_time()` 函数的输出
2. 确认数据库中最新的 `feedback_time` 值

## 日志查看

同步脚本会输出详细日志：

```bash
python scripts/sync_feedback.py 2>&1 | tee sync_log.txt
```

关键日志信息：
- `📥 Fetching feedback since: ...` - 同步起始时间
- `✅ Updated tender ...` - 成功更新的记录
- `⏭️ Skipping record: unknown URL ...` - URL 不匹配
- `⏭️ Skipping record: feedback not rated ...` - 没有评分

## 运行集成测试

```bash
# 测试完整的反馈工作流
pytest tests/test_feedback_integration.py -v

# 测试端到端流程
pytest tests/test_feedback_e2e.py -v
```

## 定时任务配置

配置 Cron 定时同步反馈：

```bash
# 每 30 分钟同步一次
*/30 * * * * cd /path/to/project && python scripts/sync_feedback.py >> logs/feedback.log 2>&1
```
