# Tavily 自动化招标数据收集系统 - 功能总结

**实施日期**: 2026-02-09
**版本**: v1.0

---

## 🎉 已完成功能

### 0. ✅ 日期过滤系统 (2026+)

**功能**: 自动过滤掉 2026 年之前发布的招标信息，只保留最新数据

**特性**:
- 支持多种日期格式（2026-01-15、2026/01/15、2026年01月15日）
- 没有日期的记录保守保留
- 详细的过滤统计显示

**文件**:
- `src/services/tender_extractor.py` - 日期验证逻辑
- `scripts/collect_export_tenders.py` - 过滤集成

**使用方法**:
```bash
# 单个公司收集（自动过滤）
python3 scripts/collect_export_tenders.py company 比亚迪

# 批量收集（自动过滤）
python3 scripts/collect_export_tenders.py batch --batch-mode
```

**输出示例**:
```
📅 过滤2026年及以后的数据...
   ⚠️  过滤掉：交通运输采招网 (日期: 2025-10-28)
   ✅ 过滤了 5 条2026年之前的数据
   保留：4 条数据
```

详见 `DATE_FILTERING_FEATURE.md`

---

### 1. ✅ 物流部联系方式提取

**功能**: 专门提取物流部门的联系人和联系方式

**新增字段**:
- `logistics_department` - 物流部门名称
- `logistics_contact` - 物流部联系人
- `logistics_phone` - 物流部电话
- `logistics_email` - 物流部邮箱

**提取规则**:
- 识别物流部门关键词（物流部、供应链部、采购部等）
- 提取物流部门专用联系人
- 提取物流部门专用电话/邮箱
- 在物流相关段落中查找联系方式

**文件**: `src/services/tender_extractor.py`

**使用方法**:
```bash
python3 scripts/collect_export_tenders.py company 中远海运 --push-dingtalk
```

**钉钉推送格式**:
```
1. 中远海运 - 物流服务招标
   行业：物流运输
   【物流部】
   部门：物流部
   联系人：张经理
   电话：0755-12345678
   描述：中远海运2026年度物流服务...
   链接：https://...
```

详见 `LOGISTICS_CONTACT_FEATURE.md`

---

### 2. ✅ 自动分类系统

**功能**: 根据公司名称自动识别行业分类

**支持行业**（9大类）：
- 汽车制造（比亚迪、长安、东风等）
- 电子制造（华为、小米、联想等）
- 物流运输（顺丰、中远海运、京东物流等）
- 化工能源（中石化、中石油等）
- 医药生物（国药、恒瑞等）
- 食品饮料（茅台、五粮液等）
- 建筑工程（万科、恒大等）
- 互联网（阿里巴巴、腾讯等）
- 金融投资（工商银行、平安等）

**文件**: `src/services/company_classifier.py`

**使用示例**:
```python
from src.services.company_classifier import classify_company

industry = classify_company("比亚迪")  # 返回: "汽车制造"
industry = classify_company("顺丰")    # 返回: "物流运输"
```

---

### 3. ✅ 钉钉推送功能

**功能**: 收集完成后自动推送数据到钉钉表格

**特性**:
- 自动检测钉钉配置是否完整
- 支持批量推送
- 错误处理和重试
- 详细的推送日志

**文件**: `src/services/tavily_publisher.py`

**使用方法**:
```bash
# 推送到钉钉
python3 scripts/collect_with_tavily.py company 比亚迪 --push-dingtalk
```

**配置要求**（.env 文件）:
```env
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_SPREADSHEET_BASE_ID=your_base_id
DINGTALK_SHEET_ID_OR_NAME=招标信息
DINGTALK_OPERATOR_ID=user_unionid
```

---

### 4. ✅ 定时收集任务

**功能**: 批量收集多个公司的招标信息

**支持方式**:
1. **Bash 脚本**: `scripts/scheduled_collect.sh`
2. **Python 脚本**: `scripts/scheduled_collect.py`

**使用方法**:
```bash
# 收集默认公司列表
python3 scripts/scheduled_collect.py

# 收集指定公司
python3 scripts/scheduled_collect.py --companies "比亚迪,华为,顺丰"

# 收集并推送到钉钉
python3 scripts/scheduled_collect.py --push-dingtalk
```

**定时配置**（Cron）:
```bash
# 每12小时收集一次（8:00 和 20:00）
0 */12 * * * cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py --push-dingtalk >> logs/cron.log 2>&1
```

详见 `CRON_SETUP.md`

---

## 📁 文件结构

```
huodaiqingbaofenxifuwu/
├── src/services/
│   ├── tavily_client.py          # Tavily 搜索客户端
│   ├── url_verifier.py           # 网址验证器
│   ├── tender_extractor.py       # 信息提取器（含物流部联系方式提取）
│   ├── company_classifier.py     # 公司行业分类器
│   ├── tavily_publisher.py       # 钉钉表格推送服务
│   └── dingtalk_webhook.py       # 钉钉群 Webhook 推送服务
│
├── scripts/
│   ├── collect_with_tavily.py         # 单个收集脚本（通用）
│   ├── collect_export_tenders.py      # 出口企业专用收集脚本 ✨新增
│   ├── scheduled_collect.py           # 定时收集脚本
│   └── scheduled_collect.sh           # Bash版本定时收集
│
├── CRON_SETUP.md                      # Cron配置指南
├── DATE_FILTERING_FEATURE.md          # 日期过滤功能说明 ✨新增
├── LOGISTICS_CONTACT_FEATURE.md       # 物流部联系方式提取说明 ✨新增
├── TASKS.md                           # 任务清单（已更新）
└── plan2026-02-09.md                  # 今日计划
```

---

## 🚀 使用指南

### 单个公司收集

```bash
# 基础收集
python3 scripts/collect_with_tavily.py company 比亚迪

# 收集并推送到钉钉
python3 scripts/collect_with_tavily.py company 比亚迪 --push-dingtalk
```

### 批量定时收集

```bash
# Python版本（推荐）
python3 scripts/scheduled_collect.py

# 指定公司
python3 scripts/scheduled_collect.py --companies "比亚迪,华为,顺丰"

# 推送到钉钉
python3 scripts/scheduled_collect.py --push-dingtalk

# Bash版本
./scripts/scheduled_collect.sh
```

### 查看统计

```bash
python3 -c "import asyncio; from scripts.collect_with_tavily import show_stats; asyncio.run(show_stats())"
```

---

## 📊 测试结果

### 比亚迪收集测试
```
原始结果: 10 条
有效网址: 5 条（HTTP 200）
提取数据: 5 条
自动分类: 汽车制造
新增数据: 5 条
```

### 华为收集测试
```
原始结果: 10 条
有效网址: 7 条（HTTP 200）
提取数据: 7 条
自动分类: 电子制造
新增数据: 7 条
```

### 顺丰收集测试
```
原始结果: 10 条
有效网址: 10 条（HTTP 200）
提取数据: 10 条
自动分类: 物流运输
新增数据: 10 条
```

---

## 🎯 核心特性

### 自动化流程
1. **搜索**: 使用 Tavily API 搜索招标信息（海运出口、集装箱、物流服务）
2. **验证**: 并发验证网址可访问性（只保留 HTTP 200）
3. **提取**: 使用正则表达式提取结构化数据（含物流部联系方式）
4. **分类**: 根据公司名称自动识别行业
5. **过滤**: 只保留 2026 年及以后的数据 ✨新增
6. **去重**: 检查 URL 是否已存在
7. **保存**: 存储到数据库
8. **推送**: 可选推送到钉钉群/表格

### 性能优化
- ✅ 并发验证（最多 5 个并发）
- ✅ 智能去重（基于 URL）
- ✅ 进度显示
- ✅ 详细日志

### 数据质量
- ✅ 只保存 HTTP 200 的有效网址
- ✅ 自动过滤 2026 年之前的过期数据 ✨新增
- ✅ 自动去重避免重复数据
- ✅ 结构化数据提取（含物流部联系方式）✨新增
- ✅ 智能行业分类

---

## ⚙️ 配置要求

### 必需配置（.env）

```env
# Tavily API（必需）
TAVILY_API_KEY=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

# 数据库（必需）
DATABASE_URL=sqlite+aiosqlite:///./tender_service.db
```

### 可选配置（钉钉推送）

```env
# 钉钉应用凭证
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_SPREADSHEET_BASE_ID=your_base_id
DINGTALK_SHEET_ID_OR_NAME=招标信息
DINGTALK_OPERATOR_ID=user_unionid
```

---

## 📝 下一步优化建议

### 短期优化
1. **AI 提取增强**: 集成 OpenAI API 提高提取准确度
2. **更多公司**: 扩展目标公司列表
3. **智能调度**: 根据历史数据优化收集频率

### 长期优化
1. **数据质量评分**: 为每条数据计算质量分数
2. **智能推荐**: 基于历史数据推荐相关招标信息
3. **实时监控**: Web 界面监控收集状态
4. **数据分析**: 招标数据趋势分析和报表

---

## 🐛 故障排查

### 问题 1: 自动分类不准确

**解决方案**: 在 `src/services/company_classifier.py` 中添加更多关键词

### 问题 2: 钉钉推送失败

**检查清单**:
1. 确认环境变量已配置
2. 验证 `DINGTALK_OPERATOR_ID` 是否正确
3. 检查网络连接

### 问题 3: 定时任务未执行

**检查清单**:
1. 确认 cron 服务运行中：`sudo systemctl status crond`
2. 检查脚本权限：`chmod +x scripts/scheduled_collect.py`
3. 查看 cron 日志：`sudo tail -f /var/log/cron`

---

## 📞 技术支持

如有问题，请查看：
- `CLAUDE.md` - 项目指南
- `CRON_SETUP.md` - Cron 配置指南
- `TASKS.md` - 任务清单

---

**创建时间**: 2026-02-09
**最后更新**: 2026-02-09 16:45
**版本**: v1.2
