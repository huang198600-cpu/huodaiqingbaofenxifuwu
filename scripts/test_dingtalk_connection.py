"""
钉钉API连接测试脚本

使用方法：
1. 确保.env文件中已正确配置钉钉相关参数
2. 运行此脚本：python scripts/test_dingtalk_connection.py
"""
import asyncio
import httpx
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

# 创建共享的httpx客户端配置
def get_client():
    """获取配置好的httpx客户端"""
    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
    timeout = httpx.Timeout(30.0, connect=10.0)
    return httpx.AsyncClient(
        timeout=timeout,
        limits=limits,
        verify=True,
        follow_redirects=True
    )

async def test_access_token():
    """测试获取访问令牌"""
    print("=== 测试1: 获取访问令牌 ===")
    settings = get_settings()

    url = "https://api.dingtalk.com/v1.0/oauth2/accessToken"
    params = {
        "appKey": settings.dingtalk_app_key,
        "appSecret": settings.dingtalk_app_secret
    }

    async with get_client() as client:
        try:
            response = await client.get(url, params=params)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                if "accessToken" in data:
                    print(f"✅ 成功获取访问令牌: {data['accessToken'][:20]}...")
                    return data["accessToken"]
                else:
                    print(f"❌ 响应中没有accessToken: {data}")
                    return None
            else:
                print(f"❌ 请求失败: {response.text}")
                return None
        except httpx.ConnectError as e:
            print(f"❌ 网络连接错误: {e}")
            print("\n可能的原因：")
            print("1. 网络连接问题，请检查网络")
            print("2. 防火墙或代理设置问题")
            print("3. 钉钉API服务暂时不可用")
            return None
        except Exception as e:
            print(f"❌ 未知错误: {type(e).__name__}: {e}")
            return None

async def test_get_sheets(access_token: str):
    """测试获取所有数据表"""
    print("\n=== 测试2: 获取所有数据表 ===")
    settings = get_settings()

    # 检查是否配置了base_id
    if settings.dingtalk_spreadsheet_base_id == "your_spreadsheet_base_id":
        print("⚠️  跳过：请在.env文件中配置DINGTALK_SPREADSHEET_BASE_ID")
        return None

    url = f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets"
    headers = {
        "x-acs-dingtalk-access-token": access_token
    }

    async with get_client() as client:
        try:
            response = await client.get(url, headers=headers)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                if "sheets" in data.get("value", {}):
                    sheets = data["value"]["sheets"]
                    print(f"✅ 找到 {len(sheets)} 个数据表:")
                    for sheet in sheets:
                        print(f"   - ID: {sheet.get('sheetId')}, 名称: {sheet.get('sheetName')}")
                    return sheets
                else:
                    print(f"❌ 响应格式异常: {data}")
                    return None
            else:
                print(f"❌ 请求失败: {response.text}")
                return None
        except Exception as e:
            print(f"❌ 错误: {type(e).__name__}: {e}")
            return None

async def test_insert_record(access_token: str):
    """测试插入单条记录"""
    print("\n=== 测试3: 插入测试记录 ===")
    settings = get_settings()

    # 检查是否配置了base_id
    if settings.dingtalk_spreadsheet_base_id == "your_spreadsheet_base_id":
        print("⚠️  跳过：请在.env文件中配置DINGTALK_SPREADSHEET_BASE_ID")
        return False

    url = f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/tables/{settings.dingtalk_sheet_id_or_name}/records"
    headers = {
        "x-acs-dingtalk-access-token": access_token,
        "Content-Type": "application/json"
    }

    test_record = {
        "records": [
            {
                "fields": {
                    "标题": "测试招标",
                    "公司名称": "测试公司",
                    "行业": "automotive",
                    "数据源": "manual",
                    "发布日期": "2026-02-04",
                    "截止日期": "2026-03-04",
                    "描述": "这是一条测试记录",
                    "联系方式": "测试联系方式",
                    "来源URL": "https://test.com",
                    "创建时间": "2026-02-04 10:00"
                }
            }
        ]
    }

    async with get_client() as client:
        try:
            response = await client.post(url, headers=headers, json=test_record)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                if "value" in data:
                    print(f"✅ 成功插入记录，记录ID: {data['value']}")
                    return True
                else:
                    print(f"❌ 响应格式异常: {data}")
                    return False
            else:
                print(f"❌ 请求失败: {response.text}")
                return False
        except Exception as e:
            print(f"❌ 错误: {type(e).__name__}: {e}")
            return False

async def main():
    print("钉钉API连接测试")
    print("=" * 50)

    settings = get_settings()
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"App Secret: {settings.dingtalk_app_secret[:20]}...")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet: {settings.dingtalk_sheet_id_or_name}")

    # 测试1: 获取访问令牌
    token = await test_access_token()
    if not token:
        print("\n❌ 无法获取访问令牌，请检查App Key和App Secret")
        print("\n故障排查建议：")
        print("1. 确认App Key和App Secret是否正确")
        print("2. 检查网络连接")
        print("3. 尝试使用curl测试API:")
        print('   curl -G "https://api.dingtalk.com/v1.0/oauth2/accessToken" \\')
        print('        -d "appKey=YOUR_APP_KEY" \\')
        print('        -d "appSecret=YOUR_APP_SECRET"')
        return

    # 测试2: 获取所有数据表
    sheets = await test_get_sheets(token)
    if not sheets and settings.dingtalk_spreadsheet_base_id != "your_spreadsheet_base_id":
        print("\n⚠️  无法获取数据表列表，请检查Base ID是否有权限访问")

    # 测试3: 插入记录
    if settings.dingtalk_spreadsheet_base_id != "your_spreadsheet_base_id":
        result = await test_insert_record(token)
        if result:
            print("\n✅ 所有测试通过！钉钉API配置正确")
        else:
            print("\n⚠️  插入记录失败，请检查：")
            print("1. 数据表名称是否正确")
            print("2. 数据表中是否包含所需的字段")
            print("3. 应用是否有AI表格写权限")
    else:
        print("\n⚠️  请先在.env文件中配置DINGTALK_SPREADSHEET_BASE_ID")
        print("然后重新运行此脚本")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n测试已中断")
    except Exception as e:
        print(f"\n❌ 程序异常: {type(e).__name__}: {e}")
