# 钉钉机器人Webhook配置指南

当无法直接调用钉钉API时，可以使用钉钉机器人的webhook方式推送消息。

## 什么是钉钉机器人Webhook？

钉钉机器人是钉钉群聊中的一个功能，可以通过HTTP接口向群聊发送消息。与直接调用API不同，webhook方式通常不受网络限制。

## 获取Webhook地址

### 步骤1：在钉钉群中添加自定义机器人

1. 打开钉钉群聊
2. 点击右上角 **设置** 图标
3. 选择 **智能群助手**
4. 点击 **添加机器人**
5. 选择 **自定义**

### 步骤2：配置机器人

1. 输入机器人名称，如：`招标情报推送`
2. 选择安全设置（建议选择以下之一）：
   - **加签**：生成一个密钥，更安全
   - **关键词**：设置必须包含的关键词
   - **IP地址**：限制调用IP（可选）
3. 点击 **完成**
4. 复制生成的 **Webhook地址**

Webhook地址格式：
```
https://oapi.dingtalk.com/robot/send?access_token=xxxxxxxxxxxxx
```

### 步骤3：更新配置

编辑 `scripts/publish_to_dingtalk_webhook.py` 文件，修改webhook地址：

```python
WEBHOOK_URL = "https://oapi.dingtalk.com/robot/send?access_token=你的access_token"
```

或者，将其添加到 `.env` 文件中：

```env
# 钉钉机器人webhook地址
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=你的access_token

# 如果使用了加签，还需要配置：
DINGTALK_WEBHOOK_SECRET=你的加签密钥
```

## 使用方式

### 发送测试消息

```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
python scripts/publish_to_dingtalk_webhook.py --test
```

### 推送招标信息

```bash
python scripts/publish_to_dingtalk_webhook.py
```

## 消息格式

机器人会以卡片形式发送招标信息，包含：

| 字段 | 说明 |
|------|------|
| 📢 标题 | 招标标题 |
| 公司名称 | 发布公司名称 |
| 行业 | 所属行业 |
| 数据源 | 数据来源 |
| 发布日期 | 招标发布日期 |
| 截止日期 | 投标截止日期 |
| 描述 | 招标描述（前100字） |
| 联系方式 | 联系信息 |
| 来源URL | 原始链接（可点击跳转） |

## 限制说明

1. **频率限制**：每个机器人每分钟最多发送20条消息
2. **消息数量**：每次推送最多10条招标信息
3. **文本长度**：单条消息内容不超过4096字节

## 安全建议

1. **使用加签**：建议使用加签方式验证调用来源
2. **限制关键词**：设置必须包含的关键词，防止被恶意调用
3. **定期更新**：定期更换webhook地址

## 故障排查

### 问题1：发送失败 "errcode": 310000

**原因**：IP地址不在白名单中

**解决**：在机器人设置中添加服务器IP到白名单

### 问题2：发送失败 "errcode": 300001

**原因**：关键词不匹配

**解决**：确保消息中包含设置的关键词

### 问题3：网络连接失败

**原因**：无法访问钉钉webhook地址

**解决**：
1. 检查webhook地址是否正确
2. 测试网络连接：
   ```bash
   curl -I https://oapi.dingtalk.com
   ```

## API文档

- [钉钉自定义机器人开发文档](https://open.dingtalk.com/document/robots/custom-robot-access)

---

**文档更新时间**: 2026-02-04
