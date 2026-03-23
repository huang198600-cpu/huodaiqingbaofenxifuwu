# 钉钉 AI 表格 API 完整解决方案

## 问题总结

经过大量调试，我们发现了两个关键问题：

### 1. SDK 版本错误
**错误做法：** 使用 `alibabacloud_dingtalk.notable_2_0`
**正确做法：** 使用 `alibabacloud_dingtalk.notable_1_0`

### 2. operatorId 参数缺失/错误
**错误做法：** 不提供 operatorId 或使用特殊值（如 "me", "admin"）
**正确做法：** 提供真实的用户 unionId

## 正确的实现方式

### 步骤 1: 获取用户 unionId

使用旧版 API 获取企业用户信息：

```bash
# 1. 获取 access_token
TOKEN=$(curl -s "https://oapi.dingtalk.com/gettoken?appkey=YOUR_APPKEY&appsecret=YOUR_APPSECRET" | jq -r '.access_token')

# 2. 获取部门列表
DEPT_ID=$(curl -s "https://oapi.dingtalk.com/department/list?access_token=$TOKEN" | jq -r '.department[0].id')

# 3. 获取部门用户列表
USERID=$(curl -s "https://oapi.dingtalk.com/user/list?access_token=$TOKEN&department_id=$DEPT_ID&size=1" | jq -r '.userlist[0].userid')

# 4. 获取用户详情（包含 unionid）
UNIONID=$(curl -s "https://oapi.dingtalk.com/user/get?access_token=$TOKEN&userid=$USERID" | jq -r '.unionid')

echo "UnionID: $UNIONID"
```

### 步骤 2: 使用 SDK 插入记录

```python
# -*- coding: utf-8 -*-
from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_util import models as util_models

# 创建客户端
config = open_api_models.Config()
config.protocol = 'https'
config.region_id = 'central'
client = NotableClient(config)

# 获取 access_token（使用旧版或新版 API 都可以）
import requests
response = requests.post(
    "https://api.dingtalk.com/v1.0/oauth2/accessToken",
    json={
        "appKey": "your_app_key",
        "appSecret": "your_app_secret"
    }
)
access_token = response.json()["accessToken"]

# 设置请求头
headers = notable_models.InsertRecordsHeaders()
headers.x_acs_dingtalk_access_token = access_token

# 创建记录
record = notable_models.InsertRecordsRequestRecords()
record.fields = {
    "标题": "招标标题",
    "公司名称": "公司名称",
    "行业": "automotive",
    "发布日期": "2026-02-04"
}

# 创建请求（必须提供 operator_id）
request = notable_models.InsertRecordsRequest(
    records=[record],
    operator_id='真实的用户unionid'  # 替换为实际值
)

# 调用 API
try:
    response = client.insert_records_with_options(
        'base_id',      # 替换为实际值
        'sheet_id',     # 替换为实际值
        request,
        headers,
        util_models.RuntimeOptions()
    )
    print("成功插入记录:", response)
except Exception as e:
    print("错误:", e)
```

## 关键参数说明

| 参数 | 说明 | 获取方式 |
|------|------|----------|
| `base_id` | AI 表格 ID | 从钉钉文档 URL 中获取 |
| `sheet_id` | 数据表 ID | 从 URL 参数或调用获取数据表 API 获取 |
| `operator_id` | 操作人 unionId | 通过旧版用户 API 获取 |
| `access_token` | 访问令牌 | 通过 OAuth2 API 获取 |

## 完整示例代码

参考文件：`scripts/test_final_insert.py`

```python
# -*- coding: utf-8 -*-
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_util import models as util_models
import requests

def insert_tender_record(tender_data):
    """插入招标记录到钉钉表格"""
    settings = get_settings()

    # 创建客户端
    config = open_api_models.Config()
    config.protocol = 'https'
    config.region_id = 'central'
    client = NotableClient(config)

    # 获取 access_token
    response = requests.post(
        "https://api.dingtalk.com/v1.0/oauth2/accessToken",
        json={
            "appKey": settings.dingtalk_app_key,
            "appSecret": settings.dingtalk_app_secret
        },
        timeout=30
    )
    access_token = response.json()["accessToken"]

    # 设置请求头
    headers = notable_models.InsertRecordsHeaders()
    headers.x_acs_dingtalk_access_token = access_token

    # 创建记录
    record = notable_models.InsertRecordsRequestRecords()
    record.fields = {
        "标题": tender_data["title"],
        "公司名称": tender_data["company_name"],
        "行业": tender_data["industry"],
        "发布日期": tender_data["publish_date"],
        "联系方式": tender_data.get("contact_info", ""),
        "描述": tender_data.get("description", "")
    }

    # 创建请求
    request = notable_models.InsertRecordsRequest(
        records=[record],
        operator_id=settings.dingtalk_operator_id  # 需要在配置中添加
    )

    # 调用 API
    try:
        response = client.insert_records_with_options(
            settings.dingtalk_spreadsheet_base_id,
            settings.dingtalk_sheet_id,
            request,
            headers,
            util_models.RuntimeOptions()
        )
        return True, response
    except Exception as e:
        return False, str(e)

# 使用示例
if __name__ == "__main__":
    tender = {
        "title": "比亚迪2024年度物流服务招标",
        "company_name": "比亚迪股份有限公司",
        "industry": "automotive",
        "publish_date": "2024-01-15",
        "contact_info": "李经理 13800138000",
        "description": "国内物流服务招标"
    }

    success, result = insert_tender_record(tender)
    if success:
        print("✅ 成功插入记录")
    else:
        print(f"❌ 插入失败: {result}")
```

## 配置更新

需要在 `.env` 文件中添加：

```env
# 钉钉配置
DINGTALK_APP_KEY=dingufmbc6k0gigbkosr
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_SPREADSHEET_BASE_ID=P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD
DINGTALK_SHEET_ID=fY79lPc
DINGTALK_OPERATOR_ID=dP6OnVOWaMzGzDaPVoawogiEiE  # 添加这行
```

更新 `src/config.py`:

```python
class Settings(BaseSettings):
    # ... 其他配置 ...
    dingtalk_operator_id: str = ""  # 添加这行
```

## 错误代码对照

| 错误码 | 说明 | 解决方案 |
|--------|------|----------|
| `InvalidVersion` | API 版本不正确 | 使用 `notable_1_0` SDK |
| `MissingoperatorId` | 缺少 operatorId | 提供 operator_id 参数 |
| `paramError-operatorId` | operatorId 无效 | 使用真实的用户 unionId |

## 参考文档

- [新增记录 API](https://open.dingtalk.com/document/orgapp/api-notable-insertrecords)
- [通过免登码获取用户信息](https://open.dingtalk.com/document/development/obtain-the-userid-of-a-user-by-using-the-log-free)
- [获取部门用户userid列表](https://open.dingtalk.com/document/orgapp/obtain-the-list-of-employee-ids-by-department-id)

---

**最后更新：** 2026-02-04
**状态：** ✅ 问题已解决
