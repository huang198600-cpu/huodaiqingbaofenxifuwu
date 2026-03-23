# 网络问题解决方案

## 问题描述

您的网络环境无法直接访问钉钉API (`api.dingtalk.com`)，出现 `Connection reset by peer` 错误。

```
curl: (35) Recv failure: Connection reset by peer
```

## 原因分析

1. **防火墙限制** - 公司或地区防火墙阻止访问阿里云/钉钉服务
2. **网络策略** - 网络环境对特定域名或IP有访问限制
3. **SSL/TLS问题** - 系统与钉钉API的SSL/TLS版本不兼容

## 解决方案

### 方案1：配置HTTP代理（推荐）

如果您有可用的代理服务器：

#### 步骤1：获取代理信息

常见的代理地址格式：
- `http://127.0.0.1:7890`
- `socks5://127.0.0.1:1080`
- `http://username:password@proxy-server:port`

#### 步骤2：更新.env配置

```env
# 代理配置
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

#### 步骤3：测试代理连接

```bash
# 测试curl能否通过代理访问钉钉API
curl -x http://127.0.0.1:7890 -I https://api.dingtalk.com
```

### 方案2：使用钉钉机器人Webhook

如果无法解决网络问题，可以使用钉钉机器人webhook作为替代方案。

#### 优点：
- 不受网络限制
- 配置简单
- 实时推送到群聊

#### 缺点：
- 只能发送到群聊
- 不能直接写入表格

#### 配置步骤：

参见 [钉钉机器人Webhook配置指南](DINGTALK_WEBHOOK_SETUP.md)

### 方案3：部署到云端服务器

将服务部署到云服务器上（如阿里云、腾讯云），云服务器通常可以直接访问钉钉API。

#### 推荐的云服务：
- **阿里云ECS** - 与钉钉同一网络，访问最快
- **腾讯云CVM** - 国内访问稳定
- **华为云ECS** - 企业级服务

#### 部署步骤：

1. 购买云服务器
2. 安装Python和依赖
3. 上传代码
4. 配置定时任务

```bash
# 使用docker-compose部署
cd "/path/to/project"
docker-compose up -d
```

### 方案4：使用VPN

临时使用VPN连接来测试或运行服务：

```bash
# 连接VPN后测试
curl -I https://api.dingtalk.com
```

### 方案5：使用钉钉开放平台的其他方式

#### 子账号/企业应用

考虑使用钉钉企业内部应用，通过企业网络访问：

1. 在钉钉开放平台创建企业内部应用
2. 配置应用权限
3. 使用企业授权方式调用API

## 快速测试

### 测试1：检查基本网络连接

```bash
# 检查DNS解析
nslookup api.dingtalk.com

# 检查端口连接
telnet api.dingtalk.com 443
```

### 测试2：测试代理连接

```bash
# 如果有代理，测试通过代理访问
curl -x http://your-proxy:port https://api.dingtalk.com/v1.0/oauth2/accessToken \
  -d "appKey=YOUR_KEY" \
  -d "appSecret=YOUR_SECRET"
```

### 测试3：测试webhook方案

```bash
# 使用webhook测试脚本
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
python scripts/publish_to_dingtalk_webhook.py --test
```

## 推荐方案选择

| 场景 | 推荐方案 |
|------|----------|
| 临时使用 | 方案2：Webhook |
| 长期使用 | 方案3：云服务器 |
| 有代理可用 | 方案1：HTTP代理 |
| 企业环境 | 方案5：企业应用 |

## 常见代理软件

| 软件 | 代理地址 | 说明 |
|------|----------|------|
| Clash | `http://127.0.0.1:7890` | 常用代理工具 |
| V2Ray | `http://127.0.0.1:10809` | 支持多种协议 |
| Shadowsocks | `socks5://127.0.0.1:1080` | 轻量级代理 |

## 技术支持

如果以上方案都无法解决问题，建议：

1. 联系网络管理员确认防火墙设置
2. 使用钉钉开放平台的技术支持
3. 考虑使用webhook作为替代方案

---

**文档更新时间**: 2026-02-04
