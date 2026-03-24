#!/usr/bin/env python
"""
数据库迁移脚本：添加去重哈希字段

功能：
1. 添加 source_url_hash 和 title_hash 字段
2. 为现有数据生成哈希值
3. 处理重复数据
4. 创建索引

使用方法：
    python scripts/migrations/add_dedup_hashes.py          # 执行迁移
    python scripts/migrations/add_dedup_hashes.py --status  # 查看状态
    python scripts/migrations/add_dedup_hashes.py --rollback  # 回滚（删除字段）

注意：执行前请备份数据库！
"""
import asyncio
import argparse
import sys
from datetime import datetime
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, ".")

from sqlalchemy import text
from src.models.database import async_engine, async_session_maker, TenderTable
from src.utils.url_normalizer import make_url_signature
from src.utils.title_similarity import make_title_signature


async def check_columns_exist(conn) -> bool:
    """检查哈希字段是否已存在"""
    # 根据数据库类型使用不同的查询
    db_url = str(async_engine.url)

    if "sqlite" in db_url:
        result = await conn.execute(text("PRAGMA table_info(tenders)"))
        columns = [row[1] for row in result.fetchall()]
    else:  # PostgreSQL
        result = await conn.execute(text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'tenders'
        """))
        columns = [row[0] for row in result.fetchall()]

    return "source_url_hash" in columns and "title_hash" in columns


async def get_migration_status() -> dict:
    """获取迁移状态"""
    async with async_session_maker() as session:
        async with session.begin():
            # 检查字段是否存在
            columns_exist = await check_columns_exist(session)

            if not columns_exist:
                return {
                    "status": "not_migrated",
                    "message": "哈希字段尚未添加"
                }

            # 统计数据
            result = await session.execute(text("""
                SELECT
                    COUNT(*) as total,
                    COUNT(source_url_hash) as with_url_hash,
                    COUNT(title_hash) as with_title_hash
                FROM tenders
            """))
            row = result.fetchone()

            return {
                "status": "migrated",
                "columns_exist": True,
                "total_records": row[0],
                "with_url_hash": row[1],
                "with_title_hash": row[2],
                "pending_hashes": row[0] - row[1]
            }


async def add_columns(conn):
    """添加哈希字段"""
    db_url = str(async_engine.url)

    if "sqlite" in db_url:
        # SQLite 语法
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN source_url_hash VARCHAR(64)
        """))
        await conn.execute(text("""
            ALTER TABLE tenders ADD COLUMN title_hash VARCHAR(32)
        """))
    else:
        # PostgreSQL 语法
        await conn.execute(text("""
            ALTER TABLE tenders
            ADD COLUMN IF NOT EXISTS source_url_hash VARCHAR(64),
            ADD COLUMN IF NOT EXISTS title_hash VARCHAR(32)
        """))


async def create_indexes(conn):
    """创建索引"""
    db_url = str(async_engine.url)

    if "sqlite" in db_url:
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_source_url_hash ON tenders(source_url_hash)
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_title_hash ON tenders(title_hash)
        """))
    else:
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_source_url_hash ON tenders(source_url_hash)
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_title_hash ON tenders(title_hash)
        """))


async def generate_hashes(batch_size: int = 100) -> int:
    """
    为现有数据生成哈希

    Args:
        batch_size: 批次大小

    Returns:
        int: 更新的记录数
    """
    updated = 0

    async with async_session_maker() as session:
        # 获取需要更新的记录
        result = await session.execute(text("""
            SELECT id, source_url, title FROM tenders
            WHERE source_url_hash IS NULL OR title_hash IS NULL
        """))
        rows = result.fetchall()

        print(f"需要更新 {len(rows)} 条记录...")

        for i, row in enumerate(rows):
            id_, source_url, title = row

            # 生成哈希
            url_hash = make_url_signature(source_url) if source_url else None
            title_hash = make_title_signature(title) if title else None

            if url_hash and title_hash:
                await session.execute(text("""
                    UPDATE tenders
                    SET source_url_hash = :url_hash, title_hash = :title_hash
                    WHERE id = :id
                """), {"url_hash": url_hash, "title_hash": title_hash, "id": id_})
                updated += 1

            # 批量提交
            if (i + 1) % batch_size == 0:
                await session.commit()
                print(f"已更新 {i + 1}/{len(rows)} 条记录...")

        await session.commit()

    return updated


async def handle_duplicates() -> int:
    """
    处理重复数据（保留最新的一条）

    Returns:
        int: 删除的记录数
    """
    deleted = 0

    async with async_session_maker() as session:
        # 查找重复的 URL 哈希
        result = await session.execute(text("""
            SELECT source_url_hash, COUNT(*) as cnt
            FROM tenders
            WHERE source_url_hash IS NOT NULL
            GROUP BY source_url_hash
            HAVING COUNT(*) > 1
        """))
        duplicates = result.fetchall()

        if not duplicates:
            print("没有发现重复数据")
            return 0

        print(f"发现 {len(duplicates)} 组重复数据")

        for url_hash, count in duplicates:
            # 保留最新的一条，删除其他
            await session.execute(text("""
                DELETE FROM tenders
                WHERE source_url_hash = :url_hash
                AND id NOT IN (
                    SELECT id FROM tenders
                    WHERE source_url_hash = :url_hash
                    ORDER BY created_at DESC
                    LIMIT 1
                )
            """), {"url_hash": url_hash})
            deleted += count - 1

        await session.commit()

    return deleted


async def run_migration(dry_run: bool = False):
    """
    执行迁移

    Args:
        dry_run: 是否只预览不执行
    """
    print("=" * 60)
    print("数据库迁移：添加去重哈希字段")
    print("=" * 60)

    if dry_run:
        print("\n[DRY RUN] 仅预览，不执行实际操作\n")

    # 检查当前状态
    status = await get_migration_status()
    print(f"当前状态: {status['status']}")

    if status["status"] == "migrated":
        print(f"  - 总记录数: {status['total_records']}")
        print(f"  - 已有URL哈希: {status['with_url_hash']}")
        print(f"  - 已有标题哈希: {status['with_title_hash']}")

        if status["pending_hashes"] > 0:
            print(f"\n有 {status['pending_hashes']} 条记录需要生成哈希")
            if not dry_run:
                print("\n生成哈希...")
                updated = await generate_hashes()
                print(f"已更新 {updated} 条记录")

                # 处理重复
                print("\n处理重复数据...")
                deleted = await handle_duplicates()
                print(f"已删除 {deleted} 条重复记录")
        else:
            print("\n所有记录都已生成哈希，迁移完成")
        return

    if dry_run:
        print("\n将要执行的操作:")
        print("  1. 添加 source_url_hash 字段 (VARCHAR 64)")
        print("  2. 添加 title_hash 字段 (VARCHAR 32)")
        print("  3. 为现有数据生成哈希")
        print("  4. 创建索引")
        print("  5. 处理重复数据")
        return

    # 执行迁移
    async with async_session_maker() as session:
        async with session.begin():
            print("\n1. 添加字段...")
            await add_columns(session)
            print("   字段添加完成")

    # 生成哈希
    print("\n2. 生成哈希...")
    updated = await generate_hashes()
    print(f"   已更新 {updated} 条记录")

    # 创建索引
    async with async_session_maker() as session:
        async with session.begin():
            print("\n3. 创建索引...")
            await create_indexes(session)
            print("   索引创建完成")

    # 处理重复
    print("\n4. 处理重复数据...")
    deleted = await handle_duplicates()
    print(f"   已删除 {deleted} 条重复记录")

    print("\n" + "=" * 60)
    print("迁移完成！")
    print("=" * 60)


async def rollback():
    """回滚迁移（删除哈希字段）"""
    print("=" * 60)
    print("回滚迁移：删除去重哈希字段")
    print("=" * 60)

    # 检查状态
    status = await get_migration_status()
    if status["status"] == "not_migrated":
        print("哈希字段不存在，无需回滚")
        return

    confirm = input("\n确定要回滚吗？这将删除 source_url_hash 和 title_hash 字段。(y/N): ")
    if confirm.lower() != "y":
        print("已取消")
        return

    db_url = str(async_engine.url)

    async with async_session_maker() as session:
        async with session.begin():
            if "sqlite" in db_url:
                print("\n注意: SQLite 不支持 DROP COLUMN")
                print("建议：")
                print("  1. 备份数据")
                print("  2. 删除表")
                print("  3. 重新创建表")
                print("  4. 恢复数据")
            else:
                # PostgreSQL
                print("\n删除字段...")
                await session.execute(text("""
                    ALTER TABLE tenders
                    DROP COLUMN IF EXISTS source_url_hash,
                    DROP COLUMN IF EXISTS title_hash
                """))
                print("字段已删除")

    print("\n回滚完成")


async def main():
    parser = argparse.ArgumentParser(description="数据库迁移：添加去重哈希字段")
    parser.add_argument("--status", action="store_true", help="查看迁移状态")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不执行实际操作")
    parser.add_argument("--rollback", action="store_true", help="回滚迁移")

    args = parser.parse_args()

    if args.status:
        status = await get_migration_status()
        print("迁移状态:")
        for key, value in status.items():
            print(f"  {key}: {value}")
    elif args.rollback:
        await rollback()
    else:
        await run_migration(dry_run=args.dry_run)


if __name__ == "__main__":
    asyncio.run(main())
