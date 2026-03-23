import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from src.models.database import Base
from src.config import get_settings

async def init_db():
    """初始化数据库"""
    settings = get_settings()
    engine = create_async_engine(settings.database_url)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("数据库初始化完成")

if __name__ == "__main__":
    asyncio.run(init_db())
