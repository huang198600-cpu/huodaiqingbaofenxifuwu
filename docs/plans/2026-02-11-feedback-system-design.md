# 反馈系统设计文档

> **创建日期**: 2026-02-11
> **目标**: 通过用户反馈机制自动优化搜索精准度，提升数据质量

---

## 概述

### 问题背景

当前 Tavily 自动采集系统使用固定的搜索词和过滤规则，无法从结果中学习和改进。需要引入反馈机制，让用户可以标记数据的"有用性"，系统自动分析反馈并优化搜索策略。

### 核心目标

- **优化搜索词组合**：学习哪些搜索词能找到更有价值的招标信息
- **改进过滤规则**：减少误过滤（有用信息被过滤）和漏过滤（无用信息未过滤）
- **提升数据质量**：对采集数据打分，优先推送高质量内容

### 方案选择

采用 **方案 A：数据库扩展型**（推荐）

**理由**：
- 实现简单，改动最小
- 反馈和数据绑定，不丢失上下文
- 查询效率高
- 符合 YAGNI 原则，先验证效果再考虑扩展

---

## 架构设计

### 系统架构

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│ 钉钉 AI 表格│ ──▶ │ 反馈同步器    │ ──▶ │ PostgreSQL  │
│ (用户标记)   │     │ (30分钟/次)   │     │ (存储反馈)   │
└─────────────┘     └──────────────┘     └──────┬──────┘
                                              │
                                              ▼
                                        ┌──────────────┐
                                        │ 优化引擎      │
                                        │ (统计分析)    │
                                        └──────┬───────┘
                                               │
                                               ▼
                                        ┌──────────────┐
                                        │ 配置更新      │
                                        │ (搜索词/规则) │
                                        └──────────────┘
```

### 数据流

1. 用户在钉钉表格标记记录为"有用"或"无用"
2. 定时任务每30分钟拉取反馈数据
3. 更新数据库中的 `is_useful` 字段
4. 触发优化引擎分析反馈
5. 自动生成优化建议并应用
6. 下次搜索使用新规则

---

## 数据模型

### 数据库表扩展

在 `TenderTable` 中添加反馈相关字段：

```python
# src/models/database.py

class TenderTable(Base):
    # ... 现有字段 ...

    # 反馈字段
    is_useful: Optional[bool] = Column(Boolean, nullable=True)  # True=有用, False=无用, None=未评价
    feedback_reason: Optional[str] = Column(String(200), nullable=True)  # 可选的反馈说明
    feedback_time: Optional[DateTime] = Column(DateTime, nullable=True)  # 反馈时间
    feedback_source: Optional[str] = Column(String(50), default="dingtalk")  # 反馈来源
```

### 钉钉表格字段映射

| 业务字段 | 钉钉表格列名 | 字段类型 |
|---------|-------------|---------|
| is_useful | 有用性 | single_select (选项: 有用/无用/未评价) |
| feedback_reason | 反馈说明 | text |
| feedback_time | 反馈时间 | date |

---

## 核心组件

### 1. 反馈读取器 (`src/services/feedback_reader.py`)

**职责**：从钉钉表格拉取有反馈的记录

**核心方法**：
```python
async def fetch_feedback_from_dingtalk(since: DateTime) -> List[Dict]:
    """从钉钉表格拉取指定时间后的反馈记录"""
    spreadsheet = await get_spreadsheet()

    records = await spreadsheet.get_records(
        filter=f"[有用性] != '未评价' AND [反馈时间] > '{since}'"
    )

    return records
```

**关键点**：
- 只拉取更新的记录（增量同步）
- 处理分页（钉钉 API 限制）
- 超时重试机制

### 2. 反馈同步器 (`scripts/sync_feedback.py`)

**职责**：将钉钉反馈同步到数据库

**核心方法**：
```python
async def sync_feedback_to_db(records: List[Dict]):
    """同步反馈到数据库"""
    async with async_session_maker() as session:
        for record in records:
            # 根据 source_url 匹配数据库记录
            stmt = select(TenderTable).where(
                TenderTable.source_url == record['source_url']
            )
            result = await session.execute(stmt)
            tender = result.scalar_one_or_none()

            if tender:
                tender.is_useful = record['is_useful']
                tender.feedback_time = datetime.now()
                tender.feedback_reason = record.get('feedback_reason')

        await session.commit()
```

**定时任务**：
```bash
# Crontab 配置
*/30 * * * * cd /path/to/project && python scripts/sync_feedback.py >> logs/feedback_sync.log 2>&1
```

### 3. 优化引擎 (`src/services/feedback_optimizer.py`)

**职责**：分析反馈数据，生成优化建议

**优化维度**：

**3.1 搜索词优化**
- 统计"有用"记录中出现的公司名、行业关键词
- 自动生成高优先级搜索词
- 示例：如果"比亚迪 国际物流"经常被标记有用，自动添加到搜索

**3.2 过滤规则优化**
- 统计"无用"记录中的高频词
- 自动添加到 `INTERMEDIARY_KEYWORDS`（同行关键词）
- 减少误过滤

**3.3 URL 域名优先级**
- 统计哪些域名产生"有用"结果
- URL 验证时优先访问高信誉域名

**核心方法**：
```python
class FeedbackOptimizer:
    async def analyze_feedback(self) -> Dict[str, List]:
        """分析反馈数据，生成优化建议"""
        async with async_session_maker() as session:
            # 获取最近100条有用记录
            useful = await session.execute(
                select(TenderTable).where(
                    TenderTable.is_useful == True
                ).order_by(
                    TenderTable.feedback_time.desc()
                ).limit(100)
            )

            # 提取高频词
            keywords = self.extract_keywords(useful.scalars().all())

            return {
                "new_search_terms": keywords['companies'][:10],
                "new_filter_keywords": keywords['junk'][:20],
                "trusted_domains": keywords['domains'][:15]
            }

    async def apply_optimization(self, suggestions: Dict):
        """自动应用优化建议"""
        # 更新搜索词配置
        # 更新过滤规则
        # 保存域名白名单
        # 记录优化日志

        backup_config()  # 备份当前配置

        if suggestions['new_search_terms']:
            self._update_search_terms(suggestions['new_search_terms'])

        if suggestions['new_filter_keywords']:
            self._update_filters(suggestions['new_filter_keywords'])

        log_optimization(suggestions)
```

**触发时机**：
- 每次同步反馈后自动运行
- 如果发现有价值的优化（阈值：5条以上同类反馈），自动应用
- 记录所有优化操作到日志

---

## 配置参数

```python
# src/config.py 新增配置

# 反馈同步配置
FEEDBACK_SYNC_INTERVAL = 30  # 同步间隔（分钟）
FEEDBACK_SYNC_BATCH_SIZE = 100  # 每次拉取的最大记录数

# 优化引擎配置
MIN_FEEDBACK_THRESHOLD = 5  # 最小反馈阈值（至少N条同类反馈才应用）
MAX_OPTIMIZATION_PER_RUN = 10  # 每次最多应用N条优化
ENABLE_AUTO_OPTIMIZE = True  # 是否启用自动优化
USEFUL_KEYWORDS_TOP_N = 10  # 提取前N个有用关键词
JUNK_KEYWORDS_TOP_N = 20  # 提取前N个无用关键词

# 备份配置
BACKUP_DIR = "backups/keywords"
MAX_BACKUPS = 30  # 保留最近30天备份
```

---

## 错误处理与边界情况

### 1. 反馈数据不足

**问题**：系统刚上线时没有反馈数据

**处理**：
- 使用现有规则，不进行自动优化
- 记录日志"等待反馈数据积累（当前：X 条）"
- 当反馈数据超过 MIN_FEEDBACK_THRESHOLD 时启用优化

### 2. 冲突反馈

**问题**：同一条记录多人评价，结果不一致

**处理**：
- 采用最新反馈（后评价覆盖前评价）
- 记录反馈历史到日志表（可选扩展）

### 3. 反馈滞后

**问题**：用户标记为"无用"后，该类数据已推送到钉钉

**处理**：
- 不删除已推送数据（避免数据丢失）
- 在下次搜索时应用新过滤规则
- 可选：在钉钉表格中标记为"已过滤"

### 4. 数据同步失败

**问题**：钉钉 API 超时或网络故障

**处理**：
```python
async def sync_with_retry(max_retries=3):
    for attempt in range(max_retries):
        try:
            return await fetch_feedback_from_dingtalk()
        except Exception as e:
            if attempt == max_retries - 1:
                log_error(f"同步失败: {e}")
                send_alert(f"反馈同步失败: {e}")  # 可选
                raise
            await asyncio.sleep(2 ** attempt)  # 指数退避
```

### 5. 恶意反馈

**问题**：用户误操作或恶意标记

**处理**：
- 设置优化阈值（至少5条同类反馈才应用）
- 记录所有优化操作，支持手动回滚
- 可选：用户权限控制（只有特定用户可标记）

### 6. 回滚机制

**实现**：
```python
def backup_config():
    """备份当前配置"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{BACKUP_DIR}/keywords_{timestamp}.json"

    config = {
        "search_terms": get_current_search_terms(),
        "filter_keywords": get_current_filters(),
        "timestamp": timestamp
    }

    with open(backup_path, 'w') as f:
        json.dump(config, f, ensure_ascii=False)

def rollback_config(backup_path: str):
    """回滚到指定备份"""
    with open(backup_path, 'r') as f:
        config = json.load(f)

    restore_search_terms(config['search_terms'])
    restore_filters(config['filter_keywords'])
```

---

## 测试策略

### 单元测试

**1. 反馈读取测试** (`tests/test_feedback_reader.py`)
```python
@pytest.mark.asyncio
async def test_fetch_feedback_from_dingtalk():
    """测试从钉钉拉取反馈数据"""
    # Mock 钉钉 API
    # 验证返回数据格式
    # 验证空数据处理
    # 验证增量同步逻辑

@pytest.mark.asyncio
async def test_feedback_pagination():
    """测试分页拉取"""
    # 模拟超过单页限制的数据
    # 验证自动分页处理
```

**2. 优化引擎测试** (`tests/test_feedback_optimizer.py`)
```python
@pytest.mark.asyncio
async def test_extract_keywords_from_useful_records():
    """测试从有用记录中提取关键词"""
    # 准备测试数据（模拟有用记录）
    # 验证关键词提取准确性
    # 验证阈值过滤逻辑

@pytest.mark.asyncio
async def test_optimization_threshold():
    """测试优化阈值逻辑"""
    # 准备不足阈值的数据
    # 验证不触发优化

@pytest.mark.asyncio
async def test_config_backup_and_rollback():
    """测试配置备份和回滚"""
    # 执行优化
    # 验证备份文件生成
    # 验证回滚成功
```

**3. 同步器测试** (`tests/test_feedback_sync.py`)
```python
@pytest.mark.asyncio
async def test_sync_feedback_to_db():
    """测试反馈同步到数据库"""
    # 创建测试数据
    # 模拟钉钉反馈
    # 验证数据库更新
    # 验证时间戳更新

@pytest.mark.asyncio
async def test_sync_with_duplicate_url():
    """测试 URL 匹配逻辑"""
    # 测试相同 URL 的记录更新
    # 验证正确匹配数据库记录
```

### 集成测试

**4. 完整反馈流程测试** (`tests/test_feedback_flow.py`)
```python
@pytest.mark.asyncio
async def test_feedback_sync_and_optimize():
    """测试反馈同步→优化→应用的完整流程"""
    # 1. 创建测试数据
    # 2. 模拟钉钉反馈
    # 3. 运行同步脚本
    # 4. 验证数据库更新
    # 5. 验证优化规则生成
    # 6. 验证配置更新

@pytest.mark.asyncio
async def test_end_to_end_feedback():
    """端到端测试"""
    # 1. 运行采集（生成数据）
    # 2. 推送到钉钉
    # 3. 模拟用户标记
    # 4. 运行反馈同步
    # 5. 验证下次采集使用新规则
```

### 手动验证清单

- [ ] 在钉钉表格中标记一条记录为"有用"
- [ ] 运行同步脚本，检查数据库 `is_useful` 字段是否更新
- [ ] 查看优化日志，确认关键词被提取
- [ ] 验证配置文件已备份
- [ ] 再次搜索，验证新规则是否生效
- [ ] 测试回滚功能，恢复旧配置

---

## 实施计划

### 阶段 1：数据模型和同步（基础功能）

**任务**：
1. 扩展 `TenderTable` 添加反馈字段
2. 实现 `feedback_reader.py` 拉取钉钉反馈
3. 实现 `sync_feedback.py` 同步脚本
4. 更新钉钉表格字段配置

**验证**：手动标记记录，运行同步，检查数据库更新

### 阶段 2：优化引擎（核心功能）

**任务**：
1. 实现 `feedback_optimizer.py` 分析引擎
2. 实现关键词提取算法（公司名、行业词、域名）
3. 实现配置自动更新逻辑
4. 实现配置备份和回滚

**验证**：准备测试数据，运行优化，检查规则更新

### 阶段 3：测试和文档（稳定性）

**任务**：
1. 编写单元测试和集成测试
2. 配置定时任务（Cron）
3. 编写使用文档
4. 手动验证完整流程

**验证**：所有测试通过，文档完整

### 阶段 4：部署和监控（生产环境）

**任务**：
1. 配置生产环境环境变量
2. 启动定时同步任务
3. 配置日志监控
4. 配置告警（可选）

**验证**：系统稳定运行，反馈持续优化

---

## 后续扩展路径

### 短期（3个月内）

- **反馈历史表**：记录每次反馈变更，支持分析反馈趋势
- **多人反馈聚合**：多人评价同一记录时取平均值或投票
- **反馈统计面板**：在 Web 界面展示反馈数据和优化效果

### 中期（6个月内）

- **机器学习模型**：使用反馈数据训练分类器，预测新数据价值
- **A/B 测试**：对比不同优化策略的效果
- **自动采集调优**：根据反馈动态调整采集频率和数据源

### 长期（12个月内）

- **智能推荐**：根据用户历史反馈，推荐最相关的招标信息
- **用户画像**：分析不同用户的反馈偏好，个性化推送
- **外部数据集成**：引入第三方数据源，丰富反馈维度

---

## 成功指标

### 定量指标

- **反馈率**：每周至少收到 20 条有效反馈
- **准确率提升**："有用"标记率从 30% 提升到 60%+
- **过滤优化**：误过滤率降低 50%
- **搜索效率**：相同搜索词返回的有用结果增加 40%

### 定性指标

- 用户满意度提升（通过钉钉反馈收集）
- 数据质量明显改善（垃圾信息减少）
- 系统自主运行，人工干预减少

---

## 风险与限制

### 技术风险

- **钉钉 API 变更**：官方接口可能调整，需要预留适配时间
- **性能影响**：频繁拉取可能影响钉钉 API 配额
- **数据一致性**：同步过程中的并发更新问题

### 业务风险

- **反馈不足**：用户参与度低，数据积累慢
- **恶意反馈**：错误标记导致优化方向偏离
- **过度优化**：系统过度适应当前反馈，失去泛化能力

### 缓解措施

- 设置最小反馈阈值，避免数据不足时的错误优化
- 保留配置回滚能力，快速恢复
- 定期人工审核优化建议，不盲目应用
- 监控关键指标，及时发现异常

---

## 总结

本设计实现了一个轻量级的反馈系统，通过用户标记 → 统计分析 → 自动优化的闭环，持续提升数据采集质量。

**核心优势**：
- ✅ 实现简单，快速上线
- ✅ 自动化程度高，人工干预少
- ✅ 可扩展性强，支持后续升级
- ✅ 风险可控，支持回滚

**预期效果**：
- 系统持续学习和改进
- 数据质量稳步提升
- 用户满意度提高
- 运维成本降低
