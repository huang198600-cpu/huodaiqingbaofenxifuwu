# 严格模式使用演示

## 当前状态

✅ **数据库已清空** - 所有示例数据已删除
✅ **工具已创建** - 网址验证 + 严格数据收集
✅ **文档已完善** - 详细使用指南

---

## 快速开始

### 1. 验证网址是否可访问

```bash
python3 scripts/verify_url.py
```

然后选择：
- **选项 1**: 交互式验证（逐个输入网址测试）
- **选项 2**: 检查数据库中所有网址

**示例输出：**
```
网址: https://www.baidu.com

正在验证: https://www.baidu.com
✅ HTTP 200 - 可访问

这是一个有效的网址，可以使用！
```

---

### 2. 添加真实招标数据

```bash
python3 scripts/add_tender_strict.py
```

选择 **选项 1**，然后：

**输入示例：**
```
*标题: 【招标】测试招标项目
*公司名称: 测试股份有限公司
*行业: automotive

尝试 1/3 - 请输入网址: https://www.baidu.com

正在验证: https://www.baidu.com
✅ 验证通过！HTTP 200

描述: 测试描述

联系方式: 测试采购部 010-12345678

发布日期 (默认: 2026-02-09):
截止日期 (留空则为30天后):

确认保存？(y/n): y

✅ 数据已保存！
```

**关键点：**
- ✅ 网址必须可访问（HTTP 200）
- ✅ 如果 404 或其他错误，会要求重新输入
- ✅ 最多尝试 3 次
- ✅ 最终确认后才保存

---

### 3. 批量导入 CSV（带验证）

```bash
python3 scripts/add_tender_strict.py
```

选择 **选项 2**，提供 CSV 文件路径。

**程序会：**
1. 读取 CSV 中的所有数据
2. 逐个验证网址
3. ✅ **只保存验证通过的数据**
4. ❌ 不可访问的网址自动跳过

**示例：**
```
1/5: 【招标】比亚迪股份有限公司...
   网址: https://www.byd.com/tender/123
   ❌ HTTP 404 - 跳过

2/5: 【招标】格力电器...
   网址: https://www.gree.com/supplier/tender/001
   ✅ HTTP 200
   ✓ 保存: 【招标】格力电器...

共 1 条数据验证通过，正在保存...
✅ 成功保存 1 条数据
```

---

## 实际工作流程

### 场景：从零开始收集真实数据

**步骤 1：查找招标信息**

打开浏览器，搜索企业招标：

```
搜索关键词:
- "格力电器 招标采购"
- "比亚迪 国际物流 招标"
- "三一重工 供应商平台"
```

**步骤 2：访问官网**

找到类似这样的页面：
```
https://supplier.byd.com/tender-list/
https://www.gree.com/supplier/
https://www.sanygroup.com/tender/
```

**步骤 3：找到具体招标公告**

点击进入详情页，复制网址：
```
https://supplier.byd.com/tender/detail/20260209/001
```

**步骤 4：使用工具添加数据**

```bash
python3 scripts/add_tender_strict.py
# 选择 1
```

输入信息，粘贴网址，工具会自动验证。

**步骤 5：重复收集**

收集多条数据后，推送到钉钉群：
```bash
python3 scripts/push_to_dingtalk_group.py
```

---

## 验证示例

### 测试一些网址

```bash
python3 scripts/verify_url.py
# 选择 1
```

**测试网址：**
```
# ✅ 可访问
https://www.baidu.com
https://www.byd.com
https://www.gree.com

# ❌ 不可访问（示例）
https://www.byd.com/tender/20260209
https://www.xxx.com/not-exist
```

---

## 数据库管理

### 查看当前数据量

```bash
python3 scripts/add_tender_strict.py
# 选择 3（查看统计）
```

### 清空数据库重新开始

```bash
python3 scripts/clear_database.py
```

### 验证数据库中的所有网址

```bash
python3 scripts/verify_url.py
# 选择 2
```

**输出示例：**
```
数据库中共有 5 条招标信息

1. https://www.byd.com/tender/001
   状态: ✅ HTTP 200 - 可访问

2. https://www.gree.com/supplier/123
   状态: ✅ HTTP 200 - 可访问

3. https://www.xxx.com/tender
   状态: ❌ HTTP 404 - 页面不存在
```

---

## 推送数据到钉钉群

收集足够数据后：

```bash
python3 scripts/push_to_dingtalk_group.py
```

**推送规则：**
- ✅ 每个招标信息作为独立消息
- ✅ 包含完整信息（标题、公司、行业、截止日期、描述、联系方式、网址）
- ✅ 每条消息间隔 1 秒
- ✅ 包含"招标"关键词

---

## 常见使用场景

### 场景 1：手动添加 1 条数据

```bash
python3 scripts/add_tender_strict.py
# 选择 1
# 按提示输入信息
# 粘贴真实网址
# 确认保存
```

### 场景 2：批量添加 10 条数据

1. 先从网上收集 10 个真实招标网址
2. 创建 CSV 文件
3. 运行批量导入工具
4. 等待验证完成
5. 只有验证通过的才会保存

### 场景 3：检查数据质量

```bash
# 检查所有网址
python3 scripts/verify_url.py
# 选择 2

# 如果发现不可访问的网址
# 选项 A: 清空数据库重新收集
python3 scripts/clear_database.py

# 选项 B: 手动删除问题数据（待开发）
```

---

## 工具对比

| 工具 | 用途 | 特点 |
|------|------|------|
| `add_tender_strict.py` | 添加数据 | ✅ 验证网址<br>✅ 只保存真实数据 |
| `collect_real_tenders_v2.py` | 旧版本工具 | ⚠️ 不验证网址<br>❌ 已废弃 |
| `verify_url.py` | 验证网址 | ✅ 单个或批量验证<br>✅ 检查数据库 |
| `clear_database.py` | 清空数据库 | ✅ 删除所有数据 |
| `push_to_dingtalk_group.py` | 推送钉钉 | ✅ 每条独立消息<br>✅ 包含完整信息 |

---

## 最佳实践

### ✅ 推荐做法

1. **逐条添加** - 确保每条数据都真实
2. **验证网址** - 使用工具自动验证
3. **定期检查** - 每月检查一次网址可用性
4. **及时更新** - 删除过期招标

### ❌ 避免做法

1. **不要使用示例网址** - 如 `/tender/20260209`
2. **不要编造网址** - 即使域名是真实的
3. **不要跳过验证** - 强制保存不可访问的网址
4. **不要大量收集** - 质量比数量重要

---

## 总结

**严格模式核心：**

🎯 **只收集真实可访问的招标网址**
🔍 **使用工具验证每个网址**
✅ **确保数据质量**

**快速开始：**
```bash
# 1. 添加数据（带验证）
python3 scripts/add_tender_strict.py

# 2. 验证网址
python3 scripts/verify_url.py

# 3. 推送钉钉
python3 scripts/push_to_dingtalk_group.py
```

**文档：**
- 详细指南: `docs/strict-mode-guide.md`
- 本演示: `STRICT_MODE_DEMO.md`
