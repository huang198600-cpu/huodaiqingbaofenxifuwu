#!/usr/bin/env python3
"""
钉钉反馈标记诊断工具
帮助用户检查和验证反馈标记是否成功
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.dingtalk import DingTalkClient
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_util import models as util_models

def check_table():
    """检查钉钉表格状态"""
    print("=" * 70)
    print("🔍 钉钉表格反馈标记诊断")
    print("=" * 70)

    client = DingTalkClient()
    token = client.get_access_token()

    # 获取所有记录
    headers = notable_models.GetRecordsHeaders()
    headers.x_acs_dingtalk_access_token = token

    request = notable_models.GetRecordsRequest(
        operator_id=client.operator_id
    )

    response = client._sdk_client.get_records_with_options(
        client.base_id,
        client.sheet_id,
        request,
        headers,
        util_models.RuntimeOptions()
    )

    if not response.body or not hasattr(response.body, 'records'):
        print("❌ 无法访问钉钉表格")
        return False

    records = response.body.records
    print(f"\n📊 表格信息：")
    print(f"  表格ID: {client.sheet_id}")
    print(f"  总记录数: {len(records)}")

    # 检查字段
    print(f"\n📋 字段列表（共 16 个）：")
    print("-" * 70)

    for field in records[0].fields.values() if hasattr(records[0], 'fields') else []:
        field_name = field.field_name if hasattr(field, 'field_name') else 'Unknown'
        field_type = field.field_type if hasattr(field, 'field_type') else 'Unknown'
        marker = " 🆕 反馈字段" if field_name in ['有用性', '反馈说明', '反馈时间'] else ""
        print(f"  {field_name:20} | {field_type:15} {marker}")

    # 检查反馈字段
    print(f"\n🔍 检查反馈字段状态：")
    print("-" * 70)

    feedback_field_names = ['有用性', '反馈说明', '反馈时间']

    for field_name in feedback_field_names:
        if any(field_name in field.values() if hasattr(field, 'fields') else {} for field in records):
            print(f"  ✅ '{field_name}' 字段存在")
        else:
            print(f"  ❌ '{field_name}' 字段未找到")

    # 显示前5条记录的"有用性"状态
    print(f"\n📝 前 5 条记录的'有用性'状态：")
    print("-" * 70)

    for i, record in enumerate(records[:5], 1):
        fields = record.fields if hasattr(record, 'fields') else {}

        # 获取标题
        title = fields.get("标题", {})
        title_text = title.text if hasattr(title, 'text') else "N/A"

        # 获取"有用性"
        useful = fields.get("有用性", {})
        useful_text = useful.text if hasattr(useful, 'text') else "(空)"

        # 获取"反馈时间"
        time_field = fields.get("反馈时间", {})
        time_text = time_field.text if hasattr(time_field, 'text') else "(空)"

        # 获取"反馈说明"
        reason = fields.get("反馈说明", {})
        reason_text = reason.text if hasattr(reason, 'text') else "(空)"

        # 检查是否有标记
        has_useful = useful_text not in ["(空)", "", "未评价"]
        has_time = time_text not in ["(空)", ""]
        has_reason = reason_text not in ["(空)", ""]

        status = "✅" if has_useful else "⚪"

        print(f"{i}. {status} {title_text[:40]}")
        print(f"   有用性: {useful_text}")
        if has_time or has_reason:
            print(f"   时间: {time_text}")
            print(f"   说明: {reason_text}")
        print()

    # 统计有标记的记录
    marked_count = 0
    for record in records:
        fields = record.fields if hasattr(record, 'fields') else {}
        useful = fields.get("有用性", {})
        useful_text = useful.text if hasattr(useful, 'text') else ""

        if useful_text and useful_text not in ["未评价"]:
            marked_count += 1

    print(f"\n📈 统计结果：")
    print(f"  已标记记录: {marked_count} / {len(records)}")

    if marked_count == 0:
        print(f"\n⚠️  当前没有任何标记")
        print(f"\n💡 如何标记反馈：")
        print(f"=" * 70)
        print(f"1. 打开钉钉 AI 表格")
        print(f"2. 找到任意一条招标记录")
        print(f"3. 点击该记录的'有用性'列")
        print(f"4. 从下拉菜单中选择：")
        print(f"     ✅ 有用   - 高质量客户，值得跟进")
        print(f"     ❌ 无用   - 不相关或垃圾信息")
        print(f"     ⚪ 未评价 - 还没查看过")
        print(f"5. （可选）在'反馈说明'中填写原因")
        print(f"6. 保存后等待 5 分钟，然后运行：")
        print(f"   python scripts/sync_feedback.py")
        print(f"\n📌 重要提示：")
        print(f"  • 标记时必须选择'有用'或'无用'（不能留空）")
        print(f"  • '反馈时间'是自动生成的，不需要手动填写")
        print(f"  • 建议先标记 5-10 条记录测试一下")
    else:
        print(f"\n✅ 发现 {marked_count} 条标记记录")
        print(f"   运行以下命令同步到数据库：")
        print(f"   python scripts/sync_feedback.py")

if __name__ == "__main__":
    check_table()
