# 2026+ 日期过滤功能 - 使用说明

**更新时间**: 2026-02-09 16:45

---

## 🎯 功能概述

系统现在会**自动过滤掉 2026 年之前发布的招标信息**，只保留 2026 年及以后的最新数据。

---

## 📋 为什么需要日期过滤？

1. **数据新鲜度** - 确保收集的都是最新的招标机会
2. **业务价值** - 过期的招标信息已经失去业务价值
3. **存储效率** - 避免数据库被大量过期数据占用

---

## 🔧 实现细节

### 1. 日期验证方法

**文件**: `src/services/tender_extractor.py`

```python
def validate_date_after_2026(self, publish_date_str) -> bool:
    """
    验证发布日期是否在2026年及以后

    Args:
        publish_date_str: 发布日期字符串

    Returns:
        True if date is 2026-01-01 or later
    """
    cutoff_date = datetime(2026, 1, 1)
    # 支持多种日期格式：
    # - 2026-01-15
    # - 2026/01/15
    # - 2026年01月15日
    return parsed_date >= cutoff_date
```

**支持的日期格式**：
- `2026-01-15` (标准格式)
- `2026/01/15` (斜杠分隔)
- `2026年01月15日` (中文格式)

### 2. 数据标记

在 `extract()` 方法中，每条提取的数据都会包含 `is_valid_date` 字段：

```python
extracted['is_valid_date'] = self.validate_date_after_2026(
    extracted.get('publish_date')
)
```

**字段说明**：
- `True` - 日期在 2026 年及以后，或没有日期信息（保守保留）
- `False` - 日期早于 2026 年，将被过滤

### 3. 批量过滤

**文件**: `scripts/collect_export_tenders.py`

```python
def filter_by_date(self, tenders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """过滤掉2026年之前的数据"""
    filtered_tenders = []
    for tender in tenders:
        is_valid = tender.get('is_valid_date', True)
        if is_valid:
            filtered_tenders.append(tender)
        else:
            # 显示被过滤的记录
            print("   ⚠️  过滤掉：{} (日期: {})".format(...))
    return filtered_tenders
```

---

## 📊 使用示例

### 单个公司收集（自动过滤）

```bash
python3 scripts/collect_export_tenders.py company 比亚迪
```

**输出示例**：
```
📅 过滤2026年及以后的数据...
   ⚠️  过滤掉：交通运输采招网 (日期: 2025-10-28)
   ⚠️  过滤掉：中国能源报-新能源汽车 (日期: 2023-02-06)
   ✅ 过滤了 5 条2026年之前的数据
   保留：4 条数据
```

### 批量收集（自动过滤）

```bash
python3 scripts/collect_export_tenders.py batch --batch-mode
```

**输出示例**：
```
[1/4] 比亚迪
📅 过滤2026年及以后的数据...
   ⚠️  过滤掉：旧招标 (日期: 2025-06-21)
   保留：4 条数据
✅ 比亚迪 - 收集到 3 条新数据
```

---

## ⚙️ 配置选项

### 修改过滤截止日期

如果需要修改截止日期（例如改为 2025 年），修改以下文件：

**`src/services/tender_extractor.py`** (第 433 行)

```python
# 原代码
cutoff_date = datetime(2026, 1, 1)

# 修改为（例如改为 2025 年）
cutoff_date = datetime(2025, 1, 1)
```

### 禁用日期过滤

如果不想过滤日期，可以注释掉以下行：

**`scripts/collect_export_tenders.py`** (第 321-326 行)

```python
# 步骤 3.5：过滤2026年及以后的数据
# extracted_data = self.filter_by_date(extracted_data)
# if not extracted_data:
#     print("")
#     print("⚠️  没有符合2026年要求的数据")
#     return
```

---

## 📈 测试结果

### 测试案例 1：比亚迪

```
原始结果: 10 条
有效网址: 9 条
提取数据: 9 条
过滤后: 4 条（过滤掉 5 条旧数据）
```

### 测试案例 2：海尔集团

```
原始结果: 10 条
有效网址: 7 条
提取数据: 7 条
过滤后: 4 条（过滤掉 3 条旧数据）
新增保存: 3 条
```

### 测试案例 3：批量收集（4 家公司）

```
处理公司数: 4
成功收集: 4
总新增数据: 23 条
```

---

## 💡 注意事项

1. **没有日期的记录会保留** - 如果招标信息中没有明确的发布日期，系统会保守保留（`is_valid_date = True`）

2. **日期解析容错** - 支持多种日期格式，解析失败时默认保留

3. **过滤统计** - 每次收集都会显示过滤掉的旧数据数量，方便监控数据质量

4. **数据库去重** - 日期过滤在去重之前执行，避免无效数据进入去重流程

---

## 🔍 数据质量保障

### 数据过滤流程

```
搜索结果 → URL验证 → 信息提取 → 日期过滤 → 去重 → 保存
                    ↑               ↑
               提取结构化数据   过滤2026年前数据
```

### 质量检查点

1. **URL 可访问性检查** - 只保留 HTTP 200 的网址
2. **日期有效性检查** - 只保留 2026 年及以后的数据
3. **重复数据检查** - 基于 source_url 去重

---

## 🚀 后续优化建议

1. **用户可配置截止日期** - 通过命令行参数或配置文件设置
2. **相对日期过滤** - 例如"最近 6 个月"的数据
3. **日期智能提取** - 使用 AI 提高日期识别准确率
4. **数据质量报告** - 生成过滤统计报告

---

**功能状态**: ✅ 已上线

**最后更新**: 2026-02-09 16:45

**相关文件**:
- `src/services/tender_extractor.py` - 日期验证逻辑
- `scripts/collect_export_tenders.py` - 日期过滤集成
- `LOGISTICS_CONTACT_FEATURE.md` - 物流部联系方式提取
- `TAVILY_SUMMARY.md` - Tavily 集成总结
