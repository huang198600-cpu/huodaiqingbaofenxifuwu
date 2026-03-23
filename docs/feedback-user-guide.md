# 反馈系统使用指南

## 📊 当前状态

- **数据库总记录**: 299 条
- **有反馈记录**: 6 条 (2.0%)
- **反馈状态**: 6 条有用 ✅ / 0 条无用 ❌
- **数据类型**: 测试数据

## 🎯 反馈系统工作流程

### 第 1 步：在钉钉 AI 表格中标记反馈

1. 打开钉钉 AI 表格
2. 找到真实客户的招标记录
3. 在"有用性"列中选择：
   - **有用** ✅ = 高质量客户，值得跟进
   - **无用** ❌ = 不相关、垃圾信息或同行
   - **未评价** ⚪ = 还没看过

4. （可选）在"反馈说明"中填写原因
   - 例如："已联系、有需求"、"对方是货代同行"等

### 第 2 步：系统自动收集反馈

系统每 30 分钟自动运行一次：
```bash
*/30 * * * * /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_feedback_sync.sh
```

或者手动触发：
```bash
# 立即同步反馈
python scripts/sync_feedback.py

# 立即分析优化
python scripts/analyze_and_optimize.py
```

### 第 3 步：系统自动优化

系统会自动分析所有反馈并生成优化建议：

#### ✨ 新增搜索词（来自"有用"记录）
- 从标记为"有用"的记录中提取高频关键词
- 自动添加到 Tavily 搜索配置

#### 🚫 新增过滤词（来自"无用"记录）
- 从标记为"无用"的记录中提取关键词
- 自动添加到过滤器，过滤掉类似内容

#### 🔒 可信域名（来自"有用"记录）
- 统计"有用"记录的来源域名
- URL 验证时优先访问这些域名

## 📈 优化效果预估

基于历史数据分析，当反馈达到 **30-50 条** 时：

| 反馈数量 | 优化效果 | 说明 |
|---------|---------|------|
| 5-10 条 | 基础优化 | 能识别最明显的高频词 |
| 20-30 条 | 中等优化 | 能识别不同类型客户的特征词 |
| 50+ 条 | 精准优化 | 能准确判断什么样的客户有价值 |
| 100+ 条 | 智能优化 | 可以训练 AI 模型预测客户价值 |

## 🎨 实际应用示例

### 场景 1：发现新行业机会

**标记反馈**:
```
✅ 有用：比亚迪股份有限公司 国际物流招标
✅ 有用：宁德时代 新能源车物流招标
✅ 有用：理想汽车 海运服务招标
```

**系统学习**:
- 搜索词："新能源"、"电池"、"汽车制造"
- 过滤词：货代同行常用的词

**效果**: 以后搜索"新能源物流招标"时会找到更多类似客户

### 场景 2：过滤无效信息

**标记反馈**:
```
❌ 无用：XX国际货运代理 招标公告
❌ 无用：国际物流服务有限公司 服务询价
❌ 无用：货代协会 招投标信息
```

**系统学习**:
- 过滤词："货运代理"、"货代"、"国际物流服务"

**效果**: 以后自动过滤掉货代同行的招标信息

## 🔧 监控和调整

### 查看当前优化配置

```bash
# 查看最新的优化结果
ls -lt /home/hr/huodaiqingbaofenxifuwu/backups/keywords/ | head -1

# 查看配置内容
cat /home/hr/huodaiqingbaofenxifuwu/backups/keywords/keywords_config.json.*.bak
```

### 查看反馈统计

```bash
python3 -c "
import asyncio
from sqlalchemy import select, func
from src.models.database import TenderTable, async_session_maker

async def stats():
    async with async_session_maker() as session:
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )
        with_feedback = await session.scalar(
            select(func.count()).select_from(TenderTable).where(TenderTable.is_useful.isnot(None))
        )
        useful = await session.scalar(
            select(func.count()).select_from(TenderTable).where(TenderTable.is_useful == True)
        )
        print(f'总数: {total}, 有反馈: {with_feedback}, 有用: {useful}')

asyncio.run(stats())
"
```

### 回滚优化

如果优化结果不理想：

```bash
# 1. 查看备份列表
ls -lt /home/hr/huodaiqingbaofenxifuwu/backups/keywords/

# 2. 找到要恢复的备份文件（例如前一天）
cp /home/hr/huodaiqingbaofenxifuwu/backups/keywords/keywords_config.json.YYYYMMDD_HHMMSS.bak \
   /home/hr/huodaiqingbaofenxifuwu/keywords_config.json
```

## 💡 最佳实践

### 1. 标记建议

**应该标记为"有用"** ✅：
- 真实的制造业企业（有出口需求）
- 直接客户（非中间商）
- 明确的招标公告
- 有联系方式

**应该标记为"无用"** ❌：
- 货代、货运代理公司
- 招投标网站首页
- 信息不完整
- 过期公告

### 2. 标记频率

**初期（第1周）**：每天标记 10-15 条
- 快速积累基础数据
- 覆盖主要行业类型

**中期（第2-4周）**：每天标记 5-10 条
- 补充边缘案例
- 优化过滤规则

**后期（1个月后）**：每周标记 5-10 条
- 持续优化
- 适应市场变化

### 3. 质量把控

**不要**：
- ❌ 随机标记（会影响优化质量）
- ❌ 全部标记为"有用"（无法识别无用信息）
- ❌ 只标记某一种类型（数据不均衡）

**应该**：
- ✅ 标记真实业务数据（不是测试数据）
- ✅ 兼顾不同类型（有用、无用都要有）
- ✅ 定期检查优化结果

## 📊 成功指标

系统效果提升指标：

| 指标 | 当前 | 目标 |
|------|------|------|
| 反馈率 | 2% | 10%+ |
| "有用"率 | 100% (测试) | 30-50% |
| 数据质量 | 一般 | 高（垃圾信息少） |
| 搜索精准度 | - | 提升 40%+ |

---

**开始标记反馈，让系统学习你的业务需求！** 🚀
