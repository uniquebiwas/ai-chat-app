from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.db.session import get_db
from app.models.entities import Conversation
from app.schemas import ConversationOut, ConversationDetail

router = APIRouter(prefix="/conversations", tags=["conversations"])

@router.get("", response_model=list[ConversationOut], dependencies=[Depends(require_owner)])
async def list_conversations(db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(Conversation).order_by(Conversation.updated_at.desc()))
    return rows.scalars().all()

@router.get("/{conversation_id}", response_model=ConversationDetail, dependencies=[Depends(require_owner)])
async def get_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    conversation = await db.get(Conversation, conversation_id)
    if not conversation:
        raise HTTPException(404, "Conversation not found")
    return conversation

@router.delete("/{conversation_id}", dependencies=[Depends(require_owner)])
async def delete_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    conversation = await db.get(Conversation, conversation_id)
    if not conversation:
        raise HTTPException(404, "Conversation not found")
    await db.delete(conversation)
    await db.commit()
    return {"deleted": True}
