#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - 添加AI分析字段

运行方法:
    python scripts/migrate_add_ai_fields.py
"""

import asyncio
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from src.models.database import async_engine

MIGRATION_SQL = """
-- 添加AI分析字段
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS is_logistics_company BOOLEAN DEFAULT FALSE;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_industry VARCHAR(50);
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_confidence INTEGER;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_relevance_score INTEGER;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS quality_level VARCHAR(1);
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS ai_summary VARCHAR(200);
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS analyzed_at TIMESTAMP;
ALTER TABLE tenders ADD COLUMN IF NOT EXISTS raw_content TEXT;

-- 添加索引（用于快速查询A级/B级招标）
CREATE INDEX IF NOT EXISTS idx_tenders_quality_level ON tenders(quality_level);
CREATE INDEX IF NOT EXISTS idx_tenders_ai_confidence ON tenders(ai_confidence);
CREATE INDEX IF NOT EXISTS idx_tenders_is_logistics_company ON tenders(is_logistics_company);
"""

ROLLBACK_SQL = """
-- 回滚：删除AI分析字段
ALTER TABLE tenders DROP COLUMN IF EXISTS is_logistics_company;
ALTER TABLE tenders DROP COLUMN IF EXISTS ai_industry;
ALTER TABLE tenders DROP COLUMN IF EXISTS ai_confidence;
ALTER TABLE tenders DROP COLUMN IF EXISTS ai_relevance_score;
ALTER TABLE tenders DROP COLUMN IF EXISTS quality_level;
ALTER TABLE tenders DROP COLUMN IF EXISTS ai_summary;
ALTER TABLE tenders DROP COLUMN IF EXISTS analyzed_at;
ALTER TABLE tenders DROP COLUMN IF EXISTS raw_content;

-- 删除索引
DROP INDEX IF EXISTS idx_tenders_quality_level;
DROP INDEX IF EXISTS idx_tenders_ai_confidence;
DROP INDEX IF EXISTS idx_tenders_is_logistics_company;
"""


async def migrate(rollback: bool = False):
    """执行迁移"""
    sql = ROLLBACK_SQL if rollback else MIGRATION_SQL

    print(f"{'回滚' if rollback else '执行'}数据库迁移...")

    try:
        async with async_engine.begin() as conn:
            # 分割SQL语句并逐个执行
            statements = [s.strip() for s in sql.split(';') if s.strip()]
            for stmt in statements:
                if stmt:
                    try:
                        await conn.execute(text(stmt))
                        print(f"  ✓ {stmt[:50]}...")
                    except Exception as e:
                        # 某些语句可能因为字段已存在而失败，这是可以接受的
                        if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                            print(f"  ○ 已存在: {stmt[:50]}...")
                        else:
                            raise

        print(f"✅ 迁移{'回滚' if rollback else '完成'}成功！")

    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        raise


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="数据库迁移 - 添加AI分析字段")
    parser.add_argument("--rollback", action="store_true", help="回滚迁移")
    args = parser.parse_args()

    asyncio.run(migrate(rollback=args.rollback))


if __name__ == "__main__":
    main()
