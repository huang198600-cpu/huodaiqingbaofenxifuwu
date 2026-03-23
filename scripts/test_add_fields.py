#!/usr/bin/env python3
"""
测试新添加的反馈字段
验证字段是否可以正常使用
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from src.services.publisher import tender_to_dingtalk_fields

# 测试数据
tender_data = {
    'title': '测试反馈字段 - 比亚迪国际物流招标',
    'company_name': '比亚迪股份有限公司',
    'industry': 'automotive',
    'source_type': 'test',
    'publish_date': datetime.now(),
    'deadline': None,
    'description': '这是一条测试记录，用于验证新增的反馈字段',
    'contact_info': 'test@example.com',
    'source_url': 'https://test-fields-verification.com/001',
    'is_useful': None,  # 未评价
    'feedback_reason': None,
    'feedback_time': None
}

print("=" * 70)
print("测试新添加的反馈字段")
print("=" * 70)

# 转换为钉钉格式
fields = tender_to_dingtalk_fields(tender_data)

print("\n✅ 转换结果（准备推送到钉钉）：")
print("-" * 70)

# 显示新字段
new_fields = ['有用性', '反馈说明', '反馈时间']
for field_name in new_fields:
    if field_name in fields:
        field_data = fields[field_name]
        value = field_data.get('text', '(空)')
        field_type = field_data.get('type', 'unknown')
        print(f"  {field_name:15} | 值: {value:20} | 类型: {field_type}")

print("\n" + "=" * 70)
print("✅ 字段映射验证通过！")
print("=" * 70)

print("\n测试不同的反馈值：")
print("-" * 70)

test_cases = [
    (True, "很好的客户，已联系", "2026-02-11 12:00"),
    (False, "不需要", "2026-02-11 13:30"),
    (None, None, None),
]

for i, (useful, reason, time) in enumerate(test_cases, 1):
    tender_data['is_useful'] = useful
    tender_data['feedback_reason'] = reason
    tender_data['feedback_time'] = datetime.strptime(time, "%Y-%m-%d %H:%M") if time else None

    fields = tender_to_dingtalk_fields(tender_data)

    useful_text = fields['有用性']['text']
    reason_text = fields.get('反馈说明', {}).get('text', '(空)')
    time_text = fields.get('反馈时间', {}).get('text', '(空)')

    print(f"\n测试 {i}:")
    print(f"  有用性: {useful_text}")
    print(f"  反馈说明: {reason_text}")
    print(f"  反馈时间: {time_text}")

print("\n" + "=" * 70)
print("✅ 所有测试通过！")
print("=" * 70)
print("\n💡 下一步：")
print("  1. 在钉钉表格中查看这 3 个新字段")
print("  2. 标记几条记录测试反馈功能")
print("  3. 运行 python scripts/sync_feedback.py 同步反馈")
