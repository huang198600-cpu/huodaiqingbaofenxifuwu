# Tavily 收集系统 - 快速使用指南

## 🚀 快速开始

### 1. 单个公司收集（最常用）

```bash
# 收集比亚迪的招标信息
python3 scripts/collect_with_tavily.py company 比亚迪

# 收集并推送到钉钉
python3 scripts/collect_with_tavily.py company 比亚迪 --push-dingtalk
```

**输出示例**:
```
============================================================
Tavily 招标数据收集管道
============================================================

🔍 搜索招标信息...
   按公司搜索: 比亚迪
✅ 找到 10 条搜索结果

🔗 验证网址可访问性...
✅ 5/10 个网址有效

📝 提取结构化信息...
   行业分布: 汽车制造:5
✅ 提取了 5 条记录

💾 保存到数据库...
✅ 成功保存 5 条招标信息

✅ 收集完成！
原始结果: 10 条
有效网址: 5 条
提取数据: 5 条
新增数据: 5 条
```

---

### 2. 批量定时收集

```bash
# 收集默认公司列表（比亚迪、华为、长安、东风等）
python3 scripts/scheduled_collect.py

# 收集指定公司
python3 scripts/scheduled_collect.py --companies "比亚迪,华为,顺丰"

# 收集并推送到钉钉
python3 scripts/scheduled_collect.py --push-dingtalk
```

**输出示例**:
```
============================================================
定时收集招标信息
============================================================
开始时间: 2026-02-09 15:30:00
收集公司数: 3
钉钉推送: 已启用
============================================================

[1/3] 比亚迪
✅ 比亚迪 - 成功收集 5 条

[2/3] 华为
✅ 华为 - 成功收集 7 条

[3/3] 顺丰
✅ 顺丰 - 成功收集 10 条

============================================================
收集完成统计
============================================================
处理公司数: 3
成功: 3
失败: 0
总新增数据: 22 条
============================================================
```

---

### 3. 按行业收集

```bash
# 收集汽车行业
python3 scripts/collect_with_tavily.py industry automotive

# 收集物流行业
python3 scripts/collect_with_tavily.py industry logistics
```

---

### 4. 按关键词收集

```bash
# 收集特定关键词
python3 scripts/collect_with_tavily.py keywords "国际物流 招标 2026"
```

---

## 📊 查看数据统计

### 查看数据库统计

```bash
python3 -c "import asyncio; from scripts.collect_with_tavily import show_stats; asyncio.run(show_stats())"
```

**输出示例**:
```
============================================================
数据库统计
============================================================
总记录数: 22

按数据源统计:
  Tavily搜索: 22 条

按公司统计 (TOP 5):
  华为: 7 条
  顺丰: 10 条
  比亚迪: 5 条
============================================================
```

---

## ⚙️ 定时任务配置

### 方式一：直接配置 Cron

```bash
# 编辑 crontab
crontab -e

# 添加以下行（每12小时收集一次并推送）
0 */12 * * * cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py --push-dingtalk >> logs/cron.log 2>&1
```

### 方式二：使用 Bash 脚本

```bash
# 编辑 crontab
crontab -e

# 添加以下行（每天早上8点运行）
0 8 * * * /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_collect.sh
```

详见 `CRON_SETUP.md`

---

## 🔍 常用场景

### 场景 1：每日定时收集主要客户

```bash
# 配置 crontab
0 8,20 * * * cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py --companies "比亚迪,华为,顺丰,京东,茅台" --push-dingtalk
```

### 场景 2：收集特定行业的招标信息

```bash
# 汽车行业
python3 scripts/collect_with_tavily.py industry automotive --push-dingtalk

# 物流行业
python3 scripts/collect_with_tavily.py industry logistics --push-dingtalk
```

### 场景 3：紧急收集（实时监控）

```bash
# 发现重要客户有新招标，立即收集
python3 scripts/collect_with_tavily.py company 比亚迪 --push-dingtalk

# 并在钉钉群通知团队
```

---

## 📋 命令行参数说明

### collect_with_tavily.py

```bash
python3 scripts/collect_with_tavily.py <mode> [query] [options]

参数:
  mode           搜索模式 (company/industry/keywords)
  query          搜索关键词

选项:
  --stats        显示数据库统计信息
  --push-dingtalk 推送到钉钉表格

示例:
  python3 scripts/collect_with_tavily.py company 比亚迪 --push-dingtalk
  python3 scripts/collect_with_tavily.py --stats
```

### scheduled_collect.py

```bash
python3 scripts/scheduled_collect.py [options]

选项:
  --companies <list>  指定公司列表（逗号分隔）
  --push-dingtalk     推送到钉钉表格

示例:
  python3 scripts/scheduled_collect.py
  python3 scripts/scheduled_collect.py --companies "比亚迪,华为"
  python3 scripts/scheduled_collect.py --push-dingtalk
```

---

## ⚠️ 注意事项

### 1. API 配额

Tavily API 有调用限制，建议：
- 不要频繁收集同一公司（建议间隔至少 1 小时）
- 使用定时任务时控制收集频率
- 优先收集重要客户

### 2. 网址验证

- 只有 HTTP 200 的网址会被保存
- 如果大部分网址被过滤，可能是：
  - 网站需要登录
  - 网站有防爬机制
  - 网址已失效

### 3. 自动分类

- 分类基于公司名称关键词
- 如果分类不准确，可以在 `src/services/company_classifier.py` 添加关键词
- 不支持的公司会被标记为"未分类"

### 4. 钉钉推送

- 需要配置完整的钉钉环境变量
- 如果推送失败，检查 `DINGTALK_OPERATOR_ID` 是否正确
- 推送失败不影响数据保存到数据库

---

## 🐛 常见问题

### Q1: 收集到的数据很少或为 0

**可能原因**:
1. 该公司最近没有发布招标信息
2. Tavily API 搜索结果质量较低
3. 网址验证过滤掉了大部分结果

**解决方案**:
- 尝试使用不同的搜索关键词
- 检查 Tavily API 配额是否用尽
- 查看日志了解详细信息

### Q2: 钉钉推送失败

**检查清单**:
1. 环境变量是否配置正确
2. `DINGTALK_OPERATOR_ID` 是否有效
3. 网络连接是否正常

**解决方案**:
```bash
# 测试钉钉配置
python3 -c "from src.services.tavily_publisher import get_publisher; p = get_publisher(); print('Enabled:', p.is_enabled())"
```

### Q3: 定时任务未执行

**检查清单**:
1. cron 服务是否运行：`sudo systemctl status crond`
2. 脚本是否有执行权限：`chmod +x scripts/scheduled_collect.py`
3. 查看 cron 日志：`sudo tail -f /var/log/cron`

---

## 📚 更多文档

- `CLAUDE.md` - 完整项目指南
- `TAVILY_SUMMARY.md` - 功能总结
- `CRON_SETUP.md` - Cron 配置详细指南
- `TASKS.md` - 任务清单和进度

---

**创建时间**: 2026-02-09
**最后更新**: 2026-02-09 15:35
