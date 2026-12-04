from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.db.session import get_db
from app.models.entities import Knowledge
from app.schemas import KnowledgeCreate, KnowledgeUpdate, KnowledgeOut

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

@router.post("", response_model=KnowledgeOut, dependencies=[Depends(require_owner)])
async def create(payload: KnowledgeCreate, db: AsyncSession = Depends(get_db)):
    item = Knowledge(**payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item

@router.get("", response_model=list[KnowledgeOut], dependencies=[Depends(require_owner)])
async def list_items(category: str | None = None, limit: int = Query(100, ge=1, le=500), db: AsyncSession = Depends(get_db)):
    stmt = select(Knowledge).order_by(Knowledge.updated_at.desc()).limit(limit)
    if category:
        stmt = stmt.where(Knowledge.category == category)
    return (await db.execute(stmt)).scalars().all()

@router.get("/{item_id}", response_model=KnowledgeOut, dependencies=[Depends(require_owner)])
async def get(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(Knowledge, item_id)
    if not item:
        raise HTTPException(404, "Knowledge record not found")
    return item

@router.put("/{item_id}", response_model=KnowledgeOut, dependencies=[Depends(require_owner)])
async def update(item_id: int, payload: KnowledgeUpdate, db: AsyncSession = Depends(get_db)):
    item = await db.get(Knowledge, item_id)
    if not item:
        raise HTTPException(404, "Knowledge record not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item

@router.delete("/{item_id}", dependencies=[Depends(require_owner)])
async def delete(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(Knowledge, item_id)
    if not item:
        raise HTTPException(404, "Knowledge record not found")
    await db.delete(item)
    await db.commit()
    return {"deleted": True}
