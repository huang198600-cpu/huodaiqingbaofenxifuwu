# 钉钉 API InvalidVersion 错误解决方案

## 问题现状

所有带 `/v1.0/` 的新版钉钉 API 调用都返回 `InvalidVersion` 错误：
```json
{"code":"InvalidVersion","message":"Specified parameter Version is not valid."}
```

## 根本原因

### 1. 应用类型问题

当前 AppKey: `dingufmbc6k0gigbkosr`

AppKey 第 4 个字符是 `u`，这不是标准的钉钉应用类型格式：

| 前缀 | 应用类型 |
|------|----------|
| `ding` + `s` + ... | 企业内部应用 (H5/小程序) |
| `ding` + `z` + ... | 企业内部应用 (钉钉小程序) |
| `suwis` + ... | 第三方企业应用 |
| `ding` + `u` + ... | ❓ 非标准格式 |

### 2. API 权限要求

根据[官方文档](https://open.dingtalk.com/document/orgapp/api-notable-insertrecords)：

| 应用类型 | 是否支持 AI 表格写入 |
|---------|---------------------|
| 企业内部应用 | ✅ 支持 (需 AI表格应用写权限) |
| 第三方企业应用 | ❌ 暂不支持 |
| 第三方个人应用 | ❌ 暂不支持 |

## 解决步骤

### 步骤 1: 检查应用类型

1. 登录 [钉钉开发者后台](https://open.dingtalk.com)
2. 进入"应用开发" → "企业内部开发"
3. 找到当前使用的应用
4. **确认应用类型是否为"企业内部应用"**

### 步骤 2: 添加 AI 表格权限

1. 在应用详情页，点击"权限管理"
2. 搜索权限关键词：`AI表格`
3. 添加以下权限：
   - **AI表格应用写权限** (必需)
   - **AI表格应用读权限** (建议同时添加)

### 步骤 3: 授权给组织

1. 添加权限后，点击"权限范围"
2. 选择"全部员工"或指定部门
3. 点击"发布"使权限生效

### 步骤 4: 检查应用版本

1. 在应用详情页，查看是否有"升级到新版 API"的提示
2. 如果有，按照提示进行升级
3. 确保应用支持新版服务端 API

### 步骤 5: 验证配置

完成上述步骤后，运行诊断脚本：
```bash
cd "/Users/hr/claude code/huodaiqingbaofenxifuwu"
python scripts/diagnose_dingtalk.py
```

## 替代方案

如果上述方法无法解决，可以考虑以下替代方案：

### 方案 A: 创建新的企业内部应用

1. 在钉钉开发者后台创建全新的企业内部应用
2. 确保应用类型正确（以 `dings` 或 `dingz` 开头）
3. 添加 AI 表格权限
4. 使用新的 AppKey/AppSecret

### 方案 B: 使用 Webhook 方式

如果 API 方式持续失败，可以使用 Webhook 推送方式：
- 实现 Webhook 接收端点
- 在钉钉表格中配置 Webhook
- 通过 Webhook 推送数据

### 方案 C: 使用导入方式

使用 CSV 导入功能：
1. 生成 CSV 文件
2. 通过钉钉表格的导入功能上传
3. 适合批量导入场景

## 技术细节

### 正确的 API 调用格式

```python
import requests

# 1. 获取 Token
token_response = requests.post(
    "https://api.dingtalk.com/v1.0/oauth2/accessToken",
    json={
        "appKey": "your_app_key",
        "appSecret": "your_app_secret"
    }
)
access_token = token_response.json()["accessToken"]

# 2. 插入记录
response = requests.post(
    f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{base_id}/sheets/{sheet_id}/records/insert",
    headers={
        "x-acs-dingtalk-access-token": access_token,
        "Content-Type": "application/json"
    },
    json={
        "records": [{
            "fields": {
                "标题": "测试招标",
                "公司名称": "比亚迪股份有限公司"
            }
        }]
    }
)
```

### 关键注意事项

1. **不要同时使用 URL 版本号和版本头**
   - ❌ `/v1.0/...` + `x-acs-dingtalk-version: v1.0`
   - ✅ 只使用 `/v1.0/...` URL 中的版本号

2. **Token 必须放在 Header 中**
   - ✅ `x-acs-dingtalk-access-token: token`
   - ❌ `?access_token=xxx` (旧版方式)

3. **Content-Type 必须正确**
   - ✅ `Content-Type: application/json`

## 参考文档

- [新增记录 API](https://open.dingtalk.com/document/orgapp/api-notable-insertrecords)
- [应用类型介绍](https://open.dingtalk.com/document/dingstart/application-type-introduction)
- [基础概念](https://open.dingtalk.com/document/orgapp/basic-concepts)
- [如何调用新版服务端API](https://open.dingtalk.com/document/orgapp-server/dingtalk-openapi-overview)

---

**最后更新：** 2026-02-04
**问题状态：** 待用户在钉钉开发者后台检查和配置应用权限
