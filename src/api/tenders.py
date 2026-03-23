from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from src.database import get_db
from src.models.database import TenderTable
from src.models.tender import IndustryType, SourceType

router = APIRouter(prefix="/api/tenders", tags=["招标信息"])

@router.get("/", response_model=List[dict])
async def list_tenders(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    industry: Optional[IndustryType] = None,
    source_type: Optional[SourceType] = None,
    is_processed: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(TenderTable)

    if industry:
        query = query.where(TenderTable.industry == industry.value)
    if source_type:
        query = query.where(TenderTable.source_type == source_type.value)
    if is_processed is not None:
        query = query.where(TenderTable.is_processed == is_processed)

    query = query.order_by(TenderTable.publish_date.desc())
    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    tenders = result.scalars().all()

    return [t.to_dict() for t in tenders]

@router.get("/stats/summary")
async def get_stats(db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count()).select_from(TenderTable))

    by_industry = await db.execute(
        select(TenderTable.industry, func.count()).group_by(TenderTable.industry)
    )
    industry_stats = {row[0]: row[1] for row in by_industry}

    return {
        "total": total,
        "by_industry": industry_stats
    }
