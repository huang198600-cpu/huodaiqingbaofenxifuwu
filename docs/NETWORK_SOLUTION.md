# 钉钉AI表格推送网络问题解决方案

## 🔴 问题诊断

### 症状
- **Webhook推送 (oapi.dingtalk.com)**: ✅ 正常工作
- **AI表格API (api.dingtalk.com)**: ❌ 连接超时/重置

### 根本原因
```
api.dingtalk.com 被企业网络防火墙/安全策略阻止
错误信息: Connection reset by peer / Read timed out
```

### 网络测试结果
| 服务 | 域名 | 状态 | 用途 |
|------|------|------|------|
| 钉钉Webhook | oapi.dingtalk.com | ✅ 可访问 | 群聊消息推送 |
| 钉钉登录 | login.dingtalk.com | ✅ 可访问 | 用户登录 |
| 钉钉AI表格API | api.dingtalk.com | ❌ 被阻止 | AI表格数据操作 |

---

## 💡 解决方案

### 方案1: 配置企业代理服务器（推荐）

#### 步骤：
1. **获取企业代理地址**
   ```bash
   # 常见代理格式
   http://proxy.company.com:8080
   https://proxy.company.com:8443
   socks5://proxy.company.com:1080
   ```

2. **配置环境变量**

   **方式A: 修改.env文件**
   ```bash
   # 在 .env 文件中添加
   HTTP_PROXY=http://proxy-host:port
   HTTPS_PROXY=http://proxy-host:port
   ```

   **方式B: 命令行临时设置**
   ```bash
   export HTTPS_PROXY=http://proxy-host:port
   cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
   python scripts/publish_to_dingtalk.py
   ```

3. **验证代理配置**
   ```bash
   # 测试代理是否工作
   curl -x http://proxy-host:port https://api.dingtalk.com -I
   ```

### 方案2: 联系IT部门添加白名单

#### 需要添加到白名单的域名：
- `api.dingtalk.com`
- `oapi.dingtalk.com`
- `dingtalk.com`
- `alibabacloud.com`

#### 联系话术：
> "我需要使用钉钉AI表格API进行数据推送，请将以下域名添加到网络白名单：
> api.dingtalk.com (端口443, HTTPS协议)
>
> 这是为了将业务数据自动同步到钉钉AI表格中，提高工作效率。"

### 方案3: 使用VPN切换网络环境

#### 操作步骤：
1. 连接到可访问外网的网络环境（如个人热点）
2. 运行推送脚本
3. 完成后切换回企业网络

```bash
# 切换到VPN后运行
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
PYTHONPATH="/Users/hr/claude code/huodaiqingbaofenxifuwu" python scripts/publish_to_dingtalk.py
```

### 方案4: 使用替代方案（Webhook）

当前Webhook推送已成功，78条招标信息已推送到钉钉群聊。

**优势：**
- 无需网络配置
- 实时推送消息
- 团队可及时查看

**限制：**
- 消息保存在群聊中，不便于结构化管理
- 不支持数据查询和统计

---

## 🚀 快速操作指南

### 立即可用的Webhook方案
```bash
# 推送到钉钉群（当前可用）
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
python scripts/publish_to_dingtalk_webhook.py
```

### 需要配置后的AI表格方案
```bash
# 1. 配置代理
export HTTPS_PROXY=http://your-proxy:port

# 2. 推送到AI表格
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
PYTHONPATH="/Users/hr/claude code/huodaiqingbaofenxifuwu" python scripts/publish_to_dingtalk.py
```

---

## 📊 当前数据状态

| 项目 | 数量 | 状态 |
|------|------|------|
| 数据库记录 | 78条 | ✅ 已存储 |
| Webhook推送 | 78条 | ✅ 已完成 |
| AI表格推送 | 0条 | ❌ 网络阻止 |

---

## 🔧 技术细节

### 已实施的改进
- ✅ DingTalkClient已支持代理配置
- ✅ 支持HTTP_PROXY和HTTPS_PROXY环境变量
- ✅ 改进的错误提示信息

### 网络诊断命令
```bash
# 测试域名解析
nslookup api.dingtalk.com

# 测试端口连通性
nc -z -v api.dingtalk.com 443

# 测试HTTPS连接
curl -I https://api.dingtalk.com
```

---

## 📞 需要帮助？

如果以上方案都无法解决问题，请：

1. **检查企业网络策略**
   - 联系IT部门确认是否有防火墙规则阻止api.dingtalk.com
   - 询问是否有特定的代理服务器配置要求

2. **测试其他网络环境**
   - 尝试使用个人手机热点
   - 尝试从家庭网络连接

3. **联系钉钉技术支持**
   - 确认API服务是否正常
   - 确认账户权限配置

---

## 📝 更新日志

**2026-02-05**
- 添加代理支持到DingTalkClient
- 创建网络诊断脚本
- 更新错误提示信息
- 当前状态: 等待代理配置或网络环境切换
