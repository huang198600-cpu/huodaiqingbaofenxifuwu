# 钉钉 Webhook 推送方案 - 使用指南

## 背景

由于网络环境限制了 `api.dingtalk.com:443` 的访问，无法使用新版钉钉 API 主动推送数据。作为替代方案，可以使用 **Webhook 推送方式**。

## 方案原理

```
┌─────────────┐                     ┌──────────────┐
│  应用服务器  │                     │  钉钉 AI表格  │
│             │                     │              │
│  Webhook    │◄──── HTTP POST ────│  自动化     │
│  接收服务    │                     │              │
└─────────────┘                     └──────────────┘
```

**流程：**
1. 在本地/服务器运行 Webhook 接收服务
2. 在钉钉自动化中配置 Webhook URL
3. 钉钉检测到数据变化时，主动推送到 Webhook URL
4. Webhook 服务接收并处理数据

## 快速开始

### 1. 安装依赖

```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
pip install -r requirements.txt
```

### 2. 启动 Webhook 服务

```bash
python3 src/services/webhook_minimal.py
```

服务默认监听 `http://127.0.0.1:8083`

### 3. 测试 Webhook 服务

```bash
# 测试根路径
curl http://localhost:8083/

# 发送测试数据
curl -X POST http://localhost:8083/webhook/dingtalk \
  -H "Content-Type: application/json" \
  -d '{"title":"测试招标","company":"比亚迪"}'

# 查看接收的数据
curl http://localhost:8083/webhook/received
```

### 4. 配置钉钉 Webhook

#### 步骤 1：创建自动化流程

1. 打开钉钉，进入 AI 表格
2. 点击顶部菜单 **"自动化"**
3. 点击 **"新建流程"**

#### 步骤 2：配置 Webhook 触发器

1. 搜索并添加 **"Webhook"** 触发器
2. 选择 **"接收到数据时"**
3. 配置 Webhook URL：
   ```
   http://your-server-ip:8083/webhook/dingtalk
   ```

#### 步骤 3：配置数据处理

1. 添加 **"数据处理"** 步骤
2. 根据需要解析和转换数据

#### 步骤 4：保存到表格

1. 添加 **"保存到多维表"** 操作
2. 选择目标数据表
3. 字段映射：将 Webhook 数据映射到表格字段

#### 步骤 5：启用流程

1. 点击 **"启用"**
2. 测试流程是否正常工作

## 外网访问配置

如果钉钉需要访问本地 Webhook 服务，需要配置内网穿透：

### 方案 1：使用 ngrok

```bash
# 安装 ngrok
brew install ngrok

# 启动隧道
ngrok http 8083

# 会得到类似这样的 URL：
# https://abc123.ngrok.io
```

然后在钉钉中配置：`https://abc123.ngrok.io/webhook/dingtalk`

### 方案 2：使用公网服务器

将 Webhook 服务部署到有公网 IP 的服务器：

```bash
# 修改监听地址
uvicorn.run(app, host="0.0.0.0", port=8083)
```

### 方案 3：配置端口转发

在路由器中配置端口转发规则，将外网请求转发到内网服务器。

## 数据格式

### Webhook 接收的数据格式

```json
{
  "title": "比亚迪2024年度物流服务招标",
  "company_name": "比亚迪股份有限公司",
  "industry": "automotive",
  "publish_date": "2024-01-15",
  "deadline": "2024-02-15",
  "description": "邀请合格的物流服务商参与投标",
  "contact_info": "采购部 李经理 0755-89888888"
}
```

### 钉钉表格字段映射

| Webhook 字段 | 表格列名 | 类型 |
|--------------|----------|------|
| title | 标题 | 文本 |
| company_name | 公司名称 | 文本 |
| industry | 行业 | 单选 |
| publish_date | 发布日期 | 日期 |
| deadline | 截止日期 | 日期 |
| description | 描述 | 长文本 |
| contact_info | 联系方式 | 文本 |

## 高级配置

### 修改监听端口

```bash
python3 src/services/webhook_minimal.py --port 9000
```

### 修改监听地址

编辑 `src/services/webhook_minimal.py`：
```python
uvicorn.run(app, host="0.0.0.0", port=8083)
```

### 添加数据持久化

```python
@app.post("/webhook/dingtalk")
async def webhook(request: Request):
    body = await request.body()
    data = json.loads(body.decode())

    # 保存到数据库
    # save_to_database(data)

    return JSONResponse({"success": True})
```

### 添加身份验证

```python
SECRET_TOKEN = "your_secret_token"

@app.post("/webhook/dingtalk")
async def webhook(request: Request):
    # 验证 Token
    auth_header = request.headers.get("Authorization", "")
    if auth_header != f"Bearer {SECRET_TOKEN}":
        raise HTTPException(status_code=401, detail="未授权")

    # 处理数据...
```

## 故障排查

### 问题 1：服务无法启动

**检查端口占用：**
```bash
lsof -i :8083
```

**解决方法：**
- 更换端口
- 或停止占用端口的进程

### 问题 2：钉钉无法连接 Webhook

**检查防火墙：**
```bash
# 测试本地连接
curl http://localhost:8083/

# 测试外网连接
curl http://your-public-ip:8083/
```

**解决方法：**
- 配置防火墙规则
- 使用内网穿透工具
- 部署到公网服务器

### 问题 3：数据格式不匹配

**查看接收的原始数据：**
```bash
curl http://localhost:8083/webhook/received
```

**解决方法：**
- 在钉钉自动化中添加数据处理步骤
- 在 Webhook 服务中添加数据转换逻辑

## 相关文件

| 文件 | 说明 |
|------|------|
| `src/services/webhook_minimal.py` | Webhook 接收服务 |
| `scripts/test_webhook.py` | Webhook 测试脚本 |
| `docs/WEBHOOK_GUIDE.md` | 本文档 |

## 参考资料

- [钉钉连接平台 - Webhook同步数据](https://open.dingtalk.com/document/connection/webhook-sync-data)
- [钉钉自动化 - 电商评价实时同步到群并保存到多维表](https://open.dingtalk.com/document/connection/commerce-synchronizedl-time)

---

**最后更新：** 2026-02-04
**状态：** ✅ 已验证可用
