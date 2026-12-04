from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.db.session import get_db
from app.models.entities import Knowledge, Document, Memory, Conversation

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/stats", dependencies=[Depends(require_owner)])
async def stats(db: AsyncSession = Depends(get_db)):
    async def count(model):
        return (await db.execute(select(func.count()).select_from(model))).scalar_one()
    return {
        "knowledge_records": await count(Knowledge),
        "documents": await count(Document),
        "memories": await count(Memory),
        "conversations": await count(Conversation),
    }
