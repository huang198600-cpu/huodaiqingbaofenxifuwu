# 自我进化学习引擎 - 设计文档

**项目**: 货代直客招标情报服务
**版本**: v1.0
**日期**: 2026-02-24
**状态**: 设计阶段

---

## 一、项目概述

### 1.1 目标

构建持续学习机制，使系统能够自动从用户反馈中学习，不断优化搜索关键词和过滤规则，将推送信息的有用率从当前 <30% 提升到 70%+。

### 1.2 核心问题

| 问题 | 描述 |
|-----|------|
| 过滤不严 | 货代同行、国内业务等不相关信息未被过滤 |
| 搜索不准 | 搜索出来的信息质量低 |
| 缺乏理解 | 无法真正理解招标内容，仅做关键词匹配 |
| 数据源质量参差 | 不同来源的数据质量差异大，无针对性处理 |

### 1.3 设计原则

1. **渐进式演进** - 从 Phase 0 数据诊断开始，逐步建立完整 ML 闭环
2. **独立模块** - 学习引擎作为独立模块，与现有系统解耦
3. **安全过渡** - A/B 测试模式，先验证效果再接入
4. **可解释性** - 规则生成器让 ML 决策可解释
5. **完整闭环** - 特征→训练→预测→评估→规则→优化

---

## 二、系统架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    自我进化学习引擎                                │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  规则引擎 (现有) - filters.py                             │  │
│  │  • 关键词过滤                                              │  │
│  │  • 相关性打分                                              │  │
│  │  • 域名信任度                                              │  │
│  └───────────────────────────────────────────────────────────┘  │
│                             ↓                                   │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  学习引擎 (新增) - src/learning_engine/                   │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐     │  │
│  │  │特征工程      │→ │ ML 模型      │→ │ A/B 测试     │     │  │
│  │  │ FeatureEx... │  │ LR/RF        │  │ 分流+对比    │     │  │
│  │  └─────────────┘  └──────────────┘  └──────────────┘     │  │
│  │  ↓                  ↓                  ↓                   │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐     │  │
│  │  │效果评估      │  │规则生成器    │  │主动学习      │     │  │
│  │  │性能/校准     │  │ ML→规则      │  │选择待标注    │     │  │
│  │  └─────────────┘  └──────────────┘  └──────────────┘     │  │
│  └───────────────────────────────────────────────────────────┘  │
│                             ↓                                   │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  优化输出                                                  │  │
│  │  • keywords_config.json (自动优化关键词)                    │  │
│  │  • filters.py (更新过滤阈值)                               │  │
│  │  • ml_score (预测分数)                                     │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 数据流

```
1. 采集阶段
   采集器 → 招标信息 → 规则引擎过滤 → 候选集

2. 学习引擎介入（增强模式）
   候选集 → 特征提取 → ML模型推理 → 有用性概率

3. A/B 分流
   ├─ A组（规则引擎）→ 按现有逻辑推送
   └─ B组（规则+ML）→ 按ML分数调整推送

4. 反馈收集
   用户反馈 → 反馈处理器 → 特征存储 → 训练样本

5. 定期训练
   训练样本集 → 模型训练 → 新模型 → A/B验证

6. 规则生成
   模型特征重要性 → 规则生成器 → 更新关键词配置
```

---

## 三、数据模型设计

### 3.1 新增表结构

#### TrainingExample - 训练样本表

```python
CREATE TABLE training_examples (
    id SERIAL PRIMARY KEY,
    tender_id INTEGER REFERENCES tenders(id),

    -- 核心特征（结构化存储）
    relevance_score INTEGER,
    domain_trust_level VARCHAR(20),
    industry VARCHAR(50),
    source_type VARCHAR(20),
    publish_days_ago INTEGER,
    deadline_days_left INTEGER,
    title_length INTEGER,
    has_description BOOLEAN,

    -- 灵活特征（JSON存储）
    flexible_features JSON DEFAULT '{}',

    -- 标签
    label INTEGER NOT NULL,  -- 0=无用, 1=有用
    label_source VARCHAR(30),  -- user_feedback/manual_annotation/active_learning

    -- 元数据
    created_at TIMESTAMP DEFAULT NOW(),
    model_version VARCHAR(50),

    -- 索引
    INDEX idx_training_label (label),
    INDEX idx_training_domain_trust (domain_trust_level),
    INDEX idx_training_industry (industry)
);
```

#### ModelVersion - 模型版本表

```python
CREATE TABLE model_versions (
    id SERIAL PRIMARY KEY,
    version VARCHAR(50) UNIQUE NOT NULL,

    -- 模型信息
    model_type VARCHAR(50),  -- logistic_regression, random_forest
    model_config JSON,  -- 超参数

    -- 训练信息
    trained_at TIMESTAMP DEFAULT NOW(),
    training_samples INTEGER,
    feature_count INTEGER,

    -- 性能指标
    metrics JSON,  -- accuracy, precision, recall, f1, auc
    feature_importance JSON,

    -- A/B 测试结果
    ab_test_result JSON,

    -- 状态
    status VARCHAR(20) DEFAULT 'training',  -- training/ab_testing/production/deprecated
    deployed_at TIMESTAMP,
    model_path VARCHAR(255)
);
```

#### FeatureSnapshot - 特征快照表

```python
CREATE TABLE feature_snapshots (
    id SERIAL PRIMARY KEY,
    model_version VARCHAR(50) NOT NULL,
    snapshot_type VARCHAR(30),  -- training, ab_test_complete, deployment
    feature_importance JSON NOT NULL,
    summary JSON,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### ABTestConfig - A/B 测试配置表

```python
CREATE TABLE ab_test_configs (
    id SERIAL PRIMARY KEY,
    test_id VARCHAR(50) UNIQUE NOT NULL,

    -- 测试配置
    name VARCHAR(200),
    description TEXT,
    start_date TIMESTAMP NOT NULL,
    end_date TIMESTAMP,

    -- 分组配置
    split_ratio INTEGER DEFAULT 50,  -- A组百分比
    min_sample_size INTEGER DEFAULT 100,

    -- 模型配置
    model_version_a VARCHAR(50),
    model_version_b VARCHAR(50),

    -- 状态
    status VARCHAR(20) DEFAULT 'pending',
    result JSON,

    created_at TIMESTAMP DEFAULT NOW()
);
```

### 3.2 修改现有表

#### TenderTable - 新增字段

```python
ALTER TABLE tenders ADD COLUMN ab_group VARCHAR(10);
ALTER TABLE tenders ADD COLUMN ab_test_id VARCHAR(50);
ALTER TABLE tenders ADD COLUMN ml_score FLOAT;
ALTER TABLE tenders ADD COLUMN ml_score_version VARCHAR(50);
ALTER TABLE tenders ADD COLUMN ml_predicted_useful BOOLEAN;
ALTER TABLE tenders ADD COLUMN ml_confidence FLOAT;
ALTER TABLE tenders ADD COLUMN ab_assigned_at TIMESTAMP;
```

---

## 四、特征工程

### 4.1 特征列表

#### 核心特征（结构化存储）

| 特征名 | 类型 | 说明 | 范围/值 |
|--------|------|------|---------|
| relevance_score | numeric | 规则引擎分数 | 0-100 |
| domain_trust_level | categorical | 域名信任度 | high/medium/low |
| industry | categorical | 行业分类 | automotive/manufacturing/... |
| source_type | categorical | 来源类型 | official/platform/search/manual |
| publish_days_ago | numeric | 发布距今天数 | 0+ |
| deadline_days_left | numeric | 截止距今天数 | 0+ 或 NULL |
| title_length | numeric | 标题长度 | 0+ |
| has_description | binary | 是否有描述 | true/false |

#### 灵活特征（JSON存储）

| 特征名 | 类型 | 说明 |
|--------|------|------|
| title_keywords | list | 标题中的行业关键词 |
| keyword_count | numeric | 关键词数量 |
| company_type | categorical | 公司类型（制造/贸易/物流） |
| company_size | categorical | 公司规模（大/中/小） |
| is_listed | boolean | 是否上市公司 |
| deadline_urgency | categorical | 截止紧急程度（高/中/低） |
| has_deadline | boolean | 是否有截止日期 |
| is_recent | boolean | 是否最近发布（7天内） |
| company_historical_useful_rate | numeric | 该公司历史有用率 |
| source_historical_useful_rate | numeric | 该来源历史有用率 |

### 4.2 特征提取流程

```python
# 伪代码
def extract_features(tender):
    # 1. 核心特征（直接提取）
    core = {
        "relevance_score": relevance_scorer.score(tender),
        "domain_trust_level": domain_trust_mgr.get_trust_level(tender.url),
        "industry": tender.industry,
        "source_type": tender.source_type,
        "publish_days_ago": days_since(tender.publish_date),
        "deadline_days_left": days_until(tender.deadline),
        "title_length": len(tender.title),
        "has_description": bool(tender.description)
    }

    # 2. 灵活特征（复杂计算）
    flexible = {
        "title_keywords": extract_keywords(tender.title),
        "company_type": classify_company(tender.company_name),
        "company_size": estimate_size(tender.company_name),
        "deadline_urgency": calc_urgency(tender.deadline),
        # ...
    }

    return {"core": core, "flexible": flexible}
```

---

## 五、模型设计

### 5.1 模型选择

| 阶段 | 模型 | 原因 |
|------|------|------|
| MVP | Logistic Regression | 简单、可解释、训练快 |
| 完整版 | Random Forest | 准确率高、可处理非线性、特征重要性 |
| 未来（可选） | Gradient Boosting / 深度学习 | 更高精度，但需要更多数据 |

### 5.2 训练配置

```python
# Logistic Regression
{
    "max_iter": 1000,
    "class_weight": "balanced",
    "C": 1.0
}

# Random Forest
{
    "n_estimators": 100,
    "max_depth": 10,
    "min_samples_split": 5,
    "class_weight": "balanced"
}
```

### 5.3 性能指标

- **准确率 (Accuracy)**: 整体正确率
- **精确率 (Precision)**: 预测为有用中真正有用的比例
- **召回率 (Recall)**: 真正有用的被正确预测的比例
- **F1 分数**: 精确率和召回率的调和平均
- **AUC**: ROC 曲线下面积
- **交叉验证**: 5-fold CV F1 分数

---

## 六、A/B 测试设计

### 6.1 测试流程

```
1. 创建测试配置
   ├── 定义 test_id
   ├── 指定 A 组模型（通常是 baseline）
   ├── 指定 B 组模型（新训练的模型）
   └── 设置分流比例（默认 50:50）

2. 启动测试
   ├── 状态改为 running
   └── 系统开始自动分流

3. 数据收集
   ├── 新采集的招标信息自动分配到 A 或 B
   ├── 记录每组的有用率
   └── 等待足够的样本量（最少 100）

4. 分析结果
   ├── 计算两组的有用率差异
   ├── 统计显著性检验（Z-test）
   └── 生成建议

5. 决策
   ├── B 组显著更好 → 部署 B 组模型
   ├── B 组显著更差 → 继续使用 A 组
   └── 差异不显著 → 继续收集数据
```

### 6.2 分流规则

```python
import random

def assign_group(test_config, tender_id):
    """分配到 A 或 B 组"""
    # 使用哈希确保同一 ID 总是分配到同一组
    hash_val = hash(f"{test_config.test_id}:{tender_id}")
    score = hash_val % 100

    if score < test_config.split_ratio:
        return "A"
    else:
        return "B"
```

### 6.3 统计显著性

- **Z 检验**: 比较两个比例的差异
- **P 值**: < 0.05 认为显著
- **置信度**: 95% 或 99%

---

## 七、规则生成

### 7.1 规则生成逻辑

```
模型特征重要性 → 规则生成器 → 可执行规则

1. 关键词规则
   ├── 高重要性关键词特征 → 加入 useful_keywords
   └── 负相关特征 → 加入 junk_keywords

2. 域名规则
   ├── domain_trust_level_high → 加入 trusted_domains
   └── domain_trust_level_low → 加入 blocked_domains

3. 阈值规则
   └── relevance_score 重要性 → 设定最小阈值

4. 合并配置
   ├── 新规则补充现有配置
   └── 不删除已有规则
```

### 7.2 规则解释

每个生成的规则附带解释：
- 规则类型
- 重要度分数
- 生成原因

---

## 八、主动学习

### 8.1 采样策略

| 策略 | 说明 | 适用场景 |
|------|------|----------|
| uncertainty | 选择模型最不确定的样本 | 模型已有一定精度 |
| diverse | 选择多样性高的样本 | 特征空间覆盖 |
| random | 随机选择 | 冷启动 |

### 8.2 工作流程

```
1. 系统自动选择待标注样本
2. 生成标注任务列表
3. 人工/半自动标注
4. 添加到训练集
5. 重新训练模型
```

---

## 九、实施路径

### Phase 0: 数据诊断（1周）

**目标**: 评估系统当前状态，确定数据准备需求

**任务**:
- [ ] 实现 `scripts/diagnose_data.py`
- [ ] 运行诊断，生成报告
- [ ] 评估反馈数据量和质量
- [ ] 决定是否需要人工标注
- [ ] 输出: 诊断报告 + 数据准备建议

**输出**:
- 数据质量报告
- 训练数据评估
- 实施建议

---

### Phase 1: MVP 学习引擎（2-3周）

**目标**: 跑通完整流程，验证可行性

**任务**:
- [ ] 数据模型实现（TrainingExample, ModelVersion, ...）
- [ ] 特征工程实现（10个核心特征）
- [ ] 模型训练器（LogisticRegression）
- [ ] 模型预测器
- [ ] A/B 测试框架（只记录，不分流）
- [ ] CLI 工具

**输出**:
- 可运行的训练流程
- 可运行的预测流程
- 基础 A/B 测试记录

---

### Phase 2: 完整学习引擎（4-6周）

**目标**: 完整的自我学习闭环

**任务**:
- [ ] 扩展特征（30+ 特征）
- [ ] 升级模型（RandomForest）
- [ ] 真正的 A/B 分流
- [ ] 效果评估器
- [ ] 规则生成器
- [ ] 主动学习
- [ ] 定时任务集成

**输出**:
- 完整的学习引擎
- 自动规则优化
- A/B 测试自动化

---

### Phase 3: 持续优化（持续）

**目标**: 系统持续自我进化

**任务**:
- [ ] 定期重训练（每周）
- [ ] 监控模型性能
- [ ] 优化特征工程
- [ ] A/B 测试新改进
- [ ] 探索新模型

---

## 十、关键文件清单

### 新增模块

```
src/learning_engine/
├── __init__.py
├── config.py                  # 配置
├── feature_extractor.py       # 特征提取器
├── feature_processor.py       # 特征处理器
├── feature_selector.py        # 特征选择器
├── feature_validator.py       # 特征验证器
├── model_trainer.py           # 模型训练器
├── predictor.py               # 模型预测器
├── evaluator.py               # 效果评估器
├── rule_generator.py          # 规则生成器
├── cli.py                     # 命令行工具
└── feedback_processor.py      # 反馈处理器
```

### 新增脚本

```
scripts/
├── diagnose_data.py           # 数据诊断
├── annotate_samples.py        # 人工标注工具
├── create_ab_test.py          # 创建 A/B 测试
├── start_ab_test.py           # 启动 A/B 测试
├── check_ab_progress.py       # 检查 A/B 进度
└── learning_workflow.sh       # 完整工作流程
```

### 数据库变更

```
新增表:
- training_examples
- model_versions
- feature_snapshots
- ab_test_configs

修改表:
- tenders (新增 A/B 测试字段)
```

---

## 十一、依赖项

### 新增 Python 依赖

```
scikit-learn>=1.3.0       # 机器学习
pandas>=2.0.0             # 数据处理
numpy>=1.24.0             # 数值计算
joblib>=1.3.0             # 模型保存
scipy>=1.10.0             # 统计检验
```

### 环境变量

```env
# 学习引擎配置
LEARNING_ENGINE_ENABLED=true
MODEL_DIR=models/saved
MIN_TRAINING_SAMPLES=50
ACTIVE_LEARNING_ENABLED=true
```

---

## 十二、风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 冷启动数据不足 | 模型质量差 | 人工标注 100-200 条种子数据 |
| 反馈偏差 | 模型泛化差 | 主动学习，平衡采样 |
| 特征工程不准 | 模型效果差 | 从简单特征开始，逐步增加 |
| A/B 样本量不足 | 无法得出结论 | 延长测试周期，放宽阈值 |
| 模型退化 | 随时间效果下降 | 定期重训练，监控性能 |

---

## 十三、成功指标

### 短期（1个月）

- [ ] 学习引擎模块开发完成
- [ ] 成功训练第一个模型
- [ ] A/B 测试框架上线

### 中期（3个月）

- [ ] 有用率提升到 50%+
- [ ] 完成一次完整的 A/B 测试
- [ ] 规则生成器验证效果

### 长期（6个月）

- [ ] 有用率达到 70%+
- [ ] 自动重训练流程运行
- [ ] 主动学习闭环建立

---

**文档结束**

*最后更新: 2026-02-24*
