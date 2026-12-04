from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.db.session import get_db
from app.models.entities import Memory
from app.schemas import MemoryCreate, MemoryUpdate, MemoryOut

router = APIRouter(prefix="/memories", tags=["memories"])

@router.get("", response_model=list[MemoryOut], dependencies=[Depends(require_owner)])
async def list_memories(db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(Memory).order_by(Memory.updated_at.desc()))
    return rows.scalars().all()

@router.post("", response_model=MemoryOut, dependencies=[Depends(require_owner)])
async def create(payload: MemoryCreate, db: AsyncSession = Depends(get_db)):
    item = Memory(**payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item

@router.put("/{item_id}", response_model=MemoryOut, dependencies=[Depends(require_owner)])
async def update(item_id: int, payload: MemoryUpdate, db: AsyncSession = Depends(get_db)):
    item = await db.get(Memory, item_id)
    if not item:
        raise HTTPException(404, "Memory not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item

@router.delete("/{item_id}", dependencies=[Depends(require_owner)])
async def delete(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(Memory, item_id)
    if not item:
        raise HTTPException(404, "Memory not found")
    await db.delete(item)
    await db.commit()
    return {"deleted": True}

@router.post("/{item_id}/confirm", response_model=MemoryOut, dependencies=[Depends(require_owner)])
async def confirm(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(Memory, item_id)
    if not item:
        raise HTTPException(404, "Memory not found")
    item.confirmed = True
    await db.commit()
    await db.refresh(item)
    return item
