# 升级 Python 版本并部署项目实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标:** 在阿里云 Linux 服务器上安装 Python 3.10+，配置虚拟环境，安装项目依赖，并成功运行货代直客招标情报服务。

**架构:** 使用系统包管理器安装 Python 3.10，创建 Python 虚拟环境隔离项目依赖，使用 SQLite 数据库（已有），通过 FastAPI 提供 API 服务。

**技术栈:** Python 3.10, venv, FastAPI, SQLAlchemy, httpx, BeautifulSoup, 钉钉 SDK

---

## 前置检查

**当前状态:**
- 操作系统: Alibaba Cloud Linux 3 (OpenAnolis Edition)
- 当前 Python: Python 3.6.8
- 项目路径: `/home/hr/huodaiqingbaofenxifuwu`
- 数据库: SQLite (tender_service.db 已存在)

---

## Task 1: 安装 Python 3.10

**文件:**
- 系统级安装（无需修改项目文件）

**Step 1: 启用 EPEL 和 CodeReady Builder 仓库**

```bash
sudo yum install -y epel-release
sudo yum install -y https://dl.fedoraproject.org/pub/epel/epel-release-latest-8.noarch.rpm
```

**预期输出:**
- 仓库安装成功，无错误

**Step 2: 安装 Python 3.10 构建依赖**

```bash
sudo yum groupinstall -y "Development Tools"
sudo yum install -y gcc make openssl-devel bzip2-devel libffi-devel zlib-devel wget
```

**预期输出:**
- 所有依赖包安装成功

**Step 3: 下载并编译 Python 3.10**

```bash
cd /tmp
wget https://www.python.org/ftp/python/3.10.13/Python-3.10.13.tgz
tar -xzf Python-3.10.13.tgz
cd Python-3.10.13
./configure --enable-optimizations --prefix=/usr/local
make -j$(nproc)
sudo make altinstall
```

**预期输出:**
- 编译成功，耗时约 5-10 分钟
- `python3.10 --version` 显示 Python 3.10.13

**Step 4: 验证安装**

```bash
python3.10 --version
which python3.10
```

**预期输出:**
```
Python 3.10.13
/usr/local/bin/python3.10
```

**Step 5: 创建软链接（可选，方便使用）**

```bash
sudo ln -sf /usr/local/bin/python3.10 /usr/local/bin/python3
sudo ln -sf /usr/local/bin/pip3.10 /usr/local/bin/pip3
```

**预期输出:**
- 无错误

---

## Task 2: 创建 Python 虚拟环境

**文件:**
- 创建: `/home/hr/huodaiqingbaofenxifuwu/venv/`

**Step 1: 返回项目目录**

```bash
cd /home/hr/huodaiqingbaofenxifuwu
pwd
```

**预期输出:**
```
/home/hr/huodaiqingbaofenxifuwu
```

**Step 2: 使用 Python 3.10 创建虚拟环境**

```bash
python3.10 -m venv venv
```

**预期输出:**
- 无错误，venv 目录创建成功

**Step 3: 激活虚拟环境**

```bash
source venv/bin/activate
```

**预期输出:**
- 命令提示符前出现 `(venv)` 标记

**Step 4: 验证 Python 版本**

```bash
python --version
which python
```

**预期输出:**
```
Python 3.10.13
/home/hr/huodaiqingbaofenxifuwu/venv/bin/python
```

**Step 5: 升级 pip**

```bash
pip install --upgrade pip setuptools wheel
```

**预期输出:**
- pip 升级成功

**Step 6: 退出虚拟环境（测试）**

```bash
deactivate
python --version
```

**预期输出:**
- 退出后显示旧版本 Python 3.6.8
- 再次激活 `source venv/bin/activate` 后显示 3.10.13

---

## Task 3: 安装项目依赖

**文件:**
- 读取: `/home/hr/huodaiqingbaofenxifuwu/requirements.txt`
- 不修改项目文件

**Step 1: 激活虚拟环境**

```bash
cd /home/hr/huodaiqingbaofenxifuwu
source venv/bin/activate
```

**预期输出:**
- 命令提示符前出现 `(venv)` 标记

**Step 2: 安装所有依赖**

```bash
pip install -r requirements.txt
```

**预期输出:**
- 所有包安装成功，包括：
  - fastapi >= 0.115.0
  - uvicorn
  - sqlalchemy >= 2.0.23
  - pydantic >= 2.5.0
  - httpx
  - beautifulsoup4
  - lxml
  - alibabacloud-dingtalk
  - 等

**Step 3: 验证关键包安装**

```bash
pip list | grep -E "(fastapi|sqlalchemy|pydantic|httpx)"
```

**预期输出:**
```
fastapi           0.115.0 或更高
httpx             0.25.2 或更高
pydantic          2.5.0 或更高
sqlalchemy        2.0.23 或更高
```

**Step 4: 测试导入关键模块**

```bash
python -c "import fastapi; import sqlalchemy; import httpx; print('导入成功')"
```

**预期输出:**
```
导入成功
```

---

## Task 4: 验证环境配置

**文件:**
- 读取: `/home/hr/huodaiqingbaofenxifuwu/.env`
- 不修改

**Step 1: 检查 .env 文件是否存在**

```bash
ls -la .env
```

**预期输出:**
- .env 文件存在

**Step 2: 验证数据库配置**

```bash
grep DATABASE_URL .env
```

**预期输出:**
```
DATABASE_URL=sqlite+aiosqlite:///./tender_service.db
```

**Step 3: 验证钉钉配置**

```bash
grep -E "DINGTALK_APP_KEY|DINGTALK_SPREADSHEET_BASE_ID|DINGTALK_OPERATOR_ID" .env
```

**预期输出:**
- 三项配置都有值（非空）

**Step 4: 检查数据库文件**

```bash
ls -lh tender_service.db
```

**预期输出:**
- 数据库文件存在且有内容（大小 > 0）

---

## Task 5: 初始化数据库（如需要）

**文件:**
- 运行: `/home/hr/huodaiqingbaofenxifuwu/scripts/init_db.py`

**Step 1: 确保虚拟环境已激活**

```bash
cd /home/hr/huodaiqingbaofenxifuwu
source venv/bin/activate
```

**预期输出:**
- 命令提示符前出现 `(venv)` 标记

**Step 2: 运行数据库初始化脚本**

```bash
python scripts/init_db.py
```

**预期输出:**
```
数据库初始化完成
```

**Step 3: 验证数据库文件**

```bash
ls -lh tender_service.db
file tender_service.db
```

**预期输出:**
- 数据库文件存在且是 SQLite 格式

---

## Task 6: 测试 API 服务启动

**文件:**
- 运行: `/home/hr/huodaiqingbaofenxifuwu/src/main.py`
- 测试: API 端点

**Step 1: 启动 API 服务（前台测试）**

```bash
cd /home/hr/huodaiqingbaofenxifuwu
source venv/bin/activate
python src/main.py
```

**预期输出:**
```
INFO:     Started server process [PID]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Step 2: 在另一个终端测试健康检查**

```bash
curl http://localhost:8000/health
```

**预期输出:**
```json
{"status":"healthy"}
```

**Step 3: 测试根路径**

```bash
curl http://localhost:8000/
```

**预期输出:**
```json
{
  "message": "货代直客招标情报服务API",
  "version": "0.1.0",
  "status": "running"
}
```

**Step 4: 测试 API 端点**

```bash
curl http://localhost:8000/api/tenders/?limit=5
```

**预期输出:**
- JSON 格式的招标信息列表（可能是空数组或已有数据）

**Step 5: 停止服务**

在运行服务的终端按 `Ctrl+C`

**预期输出:**
```
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [PID]
```

---

## Task 7: 测试数据采集功能

**文件:**
- 运行: `/home/hr/huodaiqingbaofenxifuwu/scripts/collect_and_save.py`

**Step 1: 激活虚拟环境**

```bash
cd /home/hr/huodaiqingbaofenxifuwu
source venv/bin/activate
```

**Step 2: 测试采招网采集（少量数据）**

```bash
python scripts/collect_from_bidcenter.py
```

**预期输出:**
```
正在采集第 1 页...
找到 X 条数据
共采集到 X 条招标信息
```

**Step 3: 查询数据库验证**

```bash
python -c "
import asyncio
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable

async def check():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(TenderTable))
        count = len(result.scalars().all())
        print(f'数据库中共有 {count} 条招标信息')

asyncio.run(check())
"
```

**预期输出:**
```
数据库中共有 X 条招标信息
```

---

## Task 8: 配置后台运行（systemd 服务）

**文件:**
- 创建: `/etc/systemd/system/tender-service.service`

**Step 1: 创建 systemd 服务文件**

```bash
sudo tee /etc/systemd/system/tender-service.service > /dev/null << 'EOF'
[Unit]
Description=货代直客招标情报服务
After=network.target

[Service]
Type=simple
User=hr
WorkingDirectory=/home/hr/huodaiqingbaofenxifuwu
Environment="PATH=/home/hr/huodaiqingbaofenxifuwu/venv/bin"
ExecStart=/home/hr/huodaiqingbaofenxifuwu/venv/bin/python src/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

**预期输出:**
- 服务文件创建成功

**Step 2: 重新加载 systemd 配置**

```bash
sudo systemctl daemon-reload
```

**预期输出:**
- 无错误

**Step 3: 启动服务**

```bash
sudo systemctl start tender-service
```

**预期输出:**
- 无错误

**Step 4: 检查服务状态**

```bash
sudo systemctl status tender-service
```

**预期输出:**
```
● tender-service.service - 货代直客招标情报服务
   Loaded: loaded (/etc/systemd/system/tender-service.service; enabled)
   Active: active (running) since ...
```

**Step 5: 设置开机自启**

```bash
sudo systemctl enable tender-service
```

**预期输出:**
- 无错误

**Step 6: 查看服务日志**

```bash
sudo journalctl -u tender-service -f
```

**预期输出:**
- 实时显示服务日志
- 按 `Ctrl+C` 退出日志查看

---

## Task 9: 验证完整功能

**文件:**
- 测试: 所有主要功能

**Step 1: 测试 API 健康检查**

```bash
curl http://localhost:8000/health
```

**预期输出:**
```json
{"status":"healthy"}
```

**Step 2: 测试获取招标列表**

```bash
curl http://localhost:8000/api/tenders/
```

**预期输出:**
- JSON 格式的招标信息列表

**Step 3: 测试统计数据**

```bash
curl http://localhost:8000/api/tenders/stats/summary
```

**预期输出:**
```json
{
  "total": X,
  "by_industry": {...}
}
```

**Step 4: 测试钉钉推送（可选）**

```bash
python scripts/collect_and_push_multi.py --dry-run
```

**预期输出:**
- 显示采集到的招标信息（不实际推送）

---

## Task 10: 创建运维脚本

**文件:**
- 创建: `/home/hr/huodaiqingbaofenxifuwu/scripts/service_manage.sh`

**Step 1: 创建服务管理脚本**

```bash
cat > /home/hr/huodaiqingbaofenxifuwu/scripts/service_manage.sh << 'EOF'
#!/bin/bash
# 服务管理脚本

case "$1" in
  start)
    sudo systemctl start tender-service
    echo "服务已启动"
    ;;
  stop)
    sudo systemctl stop tender-service
    echo "服务已停止"
    ;;
  restart)
    sudo systemctl restart tender-service
    echo "服务已重启"
    ;;
  status)
    sudo systemctl status tender-service
    ;;
  logs)
    sudo journalctl -u tender-service -f
    ;;
  *)
    echo "使用方法: $0 {start|stop|restart|status|logs}"
    exit 1
    ;;
esac
EOF

chmod +x /home/hr/huodaiqingbaofenxifuwu/scripts/service_manage.sh
```

**预期输出:**
- 脚本创建成功并可执行

**Step 2: 测试脚本**

```bash
./scripts/service_manage.sh status
```

**预期输出:**
- 显示服务状态

---

## 故障排查

### 问题 1: Python 3.10 编译失败

**解决方案:**
```bash
# 确保安装了所有构建依赖
sudo yum groupinstall -y "Development Tools"
sudo yum install -y gcc make openssl-devel bzip2-devel libffi-devel zlib-devel
```

### 问题 2: pip 安装依赖失败

**解决方案:**
```bash
# 升级 pip
pip install --upgrade pip setuptools wheel

# 单独安装失败的包
pip install fastapi --no-cache-dir
```

### 问题 3: 服务启动失败

**解决方案:**
```bash
# 查看详细日志
sudo journalctl -u tender-service -n 50

# 检查端口占用
sudo netstat -tlnp | grep 8000

# 手动运行测试
cd /home/hr/huodaiqingbaofenxifuwu
source venv/bin/activate
python src/main.py
```

### 问题 4: 数据库连接错误

**解决方案:**
```bash
# 检查数据库文件权限
ls -la tender_service.db

# 如果不存在，重新初始化
python scripts/init_db.py
```

---

## 验收标准

✅ **成功标准:**
1. Python 3.10.13 安装成功并可执行
2. 虚拟环境创建成功，隔离项目依赖
3. 所有项目依赖安装无错误
4. API 服务可以正常启动和停止
5. API 端点返回正确的 JSON 数据
6. 数据采集功能正常工作
7. systemd 服务配置完成，可开机自启
8. 服务管理脚本可用

❌ **失败标准:**
1. Python 3.10 安装失败
2. 依赖安装有冲突或缺失
3. API 服务无法启动
4. 数据库连接失败
5. 钉钉配置错误（可选功能）

---

## 完成后的后续步骤

1. **监控日志** - 定期检查 `sudo journalctl -u tender-service -f`
2. **数据备份** - 定期备份 `tender_service.db` 文件
3. **更新依赖** - 定期运行 `pip install --upgrade -r requirements.txt`
4. **性能优化** - 根据实际使用情况调整采集频率和并发数
5. **安全加固** - 配置防火墙，只允许必要的端口访问
