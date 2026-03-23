# Cron 定时任务配置指南

## 概述

使用 cron 定时任务自动收集招标信息，支持每天定时运行。

---

## 方式一：使用 Bash 脚本

### 1. 测试脚本

```bash
cd /home/hr/huodaiqingbaofenxifuwu
./scripts/scheduled_collect.sh
```

### 2. 配置 Cron 任务

编辑 crontab：

```bash
crontab -e
```

添加以下任务（每天早上 8:00 运行）：

```bash
# 每天早上 8:00 收集招标信息
0 8 * * * /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_collect.sh

# 每 6 小时收集一次（8:00, 14:00, 20:00, 2:00）
0 */6 * * * /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_collect.sh
```

### 3. 查看 Cron 日志

```bash
# 查看最近的收集日志
ls -lt logs/ | head -5
cat logs/collect_$(date +%Y%m%d)*.log
```

---

## 方式二：使用 Python 脚本

### 1. 测试脚本

```bash
cd /home/hr/huodaiqingbaofenxifuwu

# 收集默认公司列表
python3 scripts/scheduled_collect.py

# 收集指定公司
python3 scripts/scheduled_collect.py --companies "比亚迪,华为,顺丰"

# 收集并推送到钉钉
python3 scripts/scheduled_collect.py --push-dingtalk
```

### 2. 配置 Cron 任务

编辑 crontab：

```bash
crontab -e
```

添加以下任务：

```bash
# 每天早上 8:00 收集招标信息
0 8 * * * cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py >> logs/cron.log 2>&1

# 每 12 小时收集一次（8:00, 20:00）
0 */12 * * * cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py >> logs/cron.log 2>&1
```

---

## Cron 表达式说明

```
*    *    *    *    *
-    -    -    -    -
|    |    |    |    |
|    |    |    |    +----- 星期几 (0-7, 0和7都表示周日)
|    |    |    +---------- 月份 (1-12)
|    |    +--------------- 日期 (1-31)
|    +-------------------- 小时 (0-23)
+------------------------- 分钟 (0-59)
```

### 常用示例

```bash
# 每天早上 8:00
0 8 * * *

# 每天晚上 20:00
0 20 * * *

# 每 6 小时
0 */6 * * *

# 每周一早上 9:00
0 9 * * 1

# 每月1号早上 10:00
0 10 1 * *

# 工作日（周一到周五）早上 9:00
0 9 * * 1-5
```

---

## 查看和管理 Cron 任务

### 查看当前用户的 cron 任务

```bash
crontab -l
```

### 编辑 cron 任务

```bash
crontab -e
```

### 删除所有 cron 任务

```bash
crontab -r
```

### 查看 Cron 服务状态

```bash
# systemctl 方式
sudo systemctl status crond
sudo systemctl start crond
sudo systemctl stop crond

# service 方式
sudo service crond status
sudo service crond start
sudo service crond stop
```

---

## 日志管理

### 日志位置

- Bash 脚本日志：`logs/collect_YYYYMMDD_HHMMSS.log`
- Python 脚本日志：`logs/cron.log`（如果配置）

### 清理旧日志

```bash
# 删除 7 天前的日志
find logs/ -name "*.log" -mtime +7 -delete

# 或添加到 cron 每天清理
0 0 * * * find /home/hr/huodaiqingbaofenxifuwu/logs/ -name "*.log" -mtime +7 -delete
```

---

## 故障排查

### 1. Cron 任务未执行

检查 cron 服务是否运行：

```bash
sudo systemctl status crond
```

### 2. 脚本权限问题

确保脚本有执行权限：

```bash
chmod +x scripts/scheduled_collect.sh
chmod +x scripts/scheduled_collect.py
```

### 3. 环境变量问题

在脚本中使用绝对路径：

```bash
# 使用绝对路径
/usr/local/bin/python3 /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_collect.py

# 或在脚本开头切换目录
cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py
```

### 4. 查看 Cron 日志

```bash
# 查看 cron 日志
sudo tail -f /var/log/cron

# 或查看系统日志
sudo tail -f /var/log/syslog | grep CRON
```

---

## 高级配置

### 发送邮件通知

在 crontab 中配置邮件：

```bash
MAILTO=your_email@example.com

0 8 * * * /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_collect.sh
```

### 错误时重试

使用脚本包装：

```bash
#!/bin/bash
# retry.sh - 重试执行脚本

MAX_RETRIES=3
RETRY_DELAY=60  # 秒

for i in $(seq 1 $MAX_RETRIES); do
    if /home/hr/huodaiqingbaofenxifuwu/scripts/scheduled_collect.py; then
        exit 0
    else
        echo "执行失败，重试 $i/$MAX_RETRIES"
        sleep $RETRY_DELAY
    fi
done

echo "重试 $MAX_RETRIES 次后仍然失败"
exit 1
```

---

## 推荐配置

### 生产环境推荐

```bash
# 每 12 小时收集一次（8:00 和 20:00）
0 */12 * * * cd /home/hr/huodaiqingbaofenxifuwu && python3 scripts/scheduled_collect.py --push-dingtalk >> logs/cron.log 2>&1

# 每天凌晨 2:00 清理 7 天前的日志
0 2 * * * find /home/hr/huodaiqingbaofenxifuwu/logs/ -name "*.log" -mtime +7 -delete
```

---

**最后更新**: 2026-02-09
