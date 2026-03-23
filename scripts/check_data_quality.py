#!/usr/bin/env python3
"""
检查招标数据质量
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import re
from sqlalchemy import select, func
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


def validate_phone(phone):
    """验证电话号码格式"""
    if not phone:
        return False, "电话为空"

    # 常见电话格式：
    # 1. 手机号：1开头的11位数字
    # 2. 座机：区号-号码，如 010-12345678, 0755-1234567
    # 3. 只有数字，长度7-11位

    # 移除所有非数字字符
    digits = re.sub(r'\D', '', phone)

    # 检查数字长度
    if len(digits) < 7 or len(digits) > 11:
        return False, f"电话号码长度异常: {phone}"

    # 检查是否以1开头（手机号）
    if digits.startswith('1') and len(digits) != 11:
        return False, f"手机号格式错误: {phone}"

    return True, ""


def validate_url(url):
    """验证网址格式"""
    if not url:
        return False, "网址为空"

    # 检查是否以http开头
    if not url.startswith('http://') and not url.startswith('https://'):
        return False, f"网址协议错误: {url}"

    # 检查是否包含域名
    if '.' not in url:
        return False, f"网址缺少域名: {url}"

    return True, ""


async def check_data_quality():
    """检查数据质量"""
    print("=" * 80)
    print("招标数据质量检查")
    print("=" * 80)

    async with AsyncSessionLocal() as session:
        # 获取所有数据
        result = await session.execute(
            select(TenderTable).order_by(TenderTable.publish_date.desc())
        )
        tenders = result.scalars().all()

        print(f"\n总数据量: {len(tenders)} 条\n")

        # 统计问题
        issues = {
            "phone_empty": [],
            "phone_invalid": [],
            "url_empty": [],
            "url_invalid": [],
            "description_empty": [],
            "deadline_missing": []
        }

        # 检查每条数据
        for tender in tenders:
            # 检查电话
            if not tender.contact_info:
                issues["phone_empty"].append(tender)
            else:
                # 提取电话号码（从contact_info中查找）
                phone_match = re.search(r'0?\d{2,3}-?\d{7,8}|1\d{10}', tender.contact_info)
                if not phone_match:
                    issues["phone_invalid"].append((tender, tender.contact_info))

            # 检查网址
            if not tender.source_url:
                issues["url_empty"].append(tender)
            else:
                valid, error = validate_url(tender.source_url)
                if not valid:
                    issues["url_invalid"].append((tender, error))

            # 检查描述
            if not tender.description or len(tender.description.strip()) < 10:
                issues["description_empty"].append(tender)

            # 检查截止日期
            if not tender.deadline:
                issues["deadline_missing"].append(tender)

        # 显示结果
        print("=" * 80)
        print("检查结果")
        print("=" * 80)

        total_issues = 0

        # 电话问题
        if issues["phone_empty"]:
            print(f"\n❌ 缺少联系方式: {len(issues['phone_empty'])} 条")
            total_issues += len(issues["phone_empty"])
            for t in issues["phone_empty"][:5]:
                print(f"   - {t.title[:50]}... (ID: {t.id})")
            if len(issues["phone_empty"]) > 5:
                print(f"   ... 还有 {len(issues['phone_empty']) - 5} 条")

        if issues["phone_invalid"]:
            print(f"\n⚠️  电话格式可能有问题: {len(issues['phone_invalid'])} 条")
            total_issues += len(issues["phone_invalid"])
            for t, contact in issues["phone_invalid"][:5]:
                print(f"   - {t.title[:40]}...")
                print(f"     联系方式: {contact}")
            if len(issues["phone_invalid"]) > 5:
                print(f"   ... 还有 {len(issues['phone_invalid']) - 5} 条")

        # 网址问题
        if issues["url_empty"]:
            print(f"\n❌ 缺少网址: {len(issues['url_empty'])} 条")
            total_issues += len(issues["url_empty"])
            for t in issues["url_empty"][:5]:
                print(f"   - {t.title[:50]}... (ID: {t.id})")
            if len(issues["url_empty"]) > 5:
                print(f"   ... 还有 {len(issues['url_empty']) - 5} 条")

        if issues["url_invalid"]:
            print(f"\n⚠️  网址格式错误: {len(issues['url_invalid'])} 条")
            total_issues += len(issues["url_invalid"])
            for t, error in issues["url_invalid"][:5]:
                print(f"   - {t.title[:40]}...")
                print(f"     错误: {error}")
            if len(issues["url_invalid"]) > 5:
                print(f"   ... 还有 {len(issues['url_invalid']) - 5} 条")

        # 描述问题
        if issues["description_empty"]:
            print(f"\n⚠️  描述过短: {len(issues['description_empty'])} 条")
            total_issues += len(issues["description_empty"])

        # 截止日期问题
        if issues["deadline_missing"]:
            print(f"\n⚠️  缺少截止日期: {len(issues['deadline_missing'])} 条")
            total_issues += len(issues["deadline_missing"])

        # 汇总
        print("\n" + "=" * 80)
        if total_issues == 0:
            print("✅ 所有数据检查通过！")
        else:
            print(f"⚠️  发现 {total_issues} 个问题需要处理")
        print("=" * 80)

        # 显示数据样本
        print("\n" + "=" * 80)
        print("数据样本（最新10条）")
        print("=" * 80)

        for i, tender in enumerate(tenders[:10], 1):
            deadline_str = tender.deadline.strftime('%Y-%m-%d') if tender.deadline else '未设置'
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry}")
            print(f"   截止: {deadline_str}")
            print(f"   联系: {tender.contact_info}")
            print(f"   网址: {tender.source_url}")


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(check_data_quality())
