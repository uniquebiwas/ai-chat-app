from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.entities import Conversation, Message

async def get_or_create_conversation(db: AsyncSession, conversation_id: int | None) -> Conversation:
    if conversation_id:
        conversation = await db.get(Conversation, conversation_id)
        if conversation:
            return conversation
    conversation = Conversation(title="New conversation")
    db.add(conversation)
    await db.flush()
    return conversation

async def recent_messages(db: AsyncSession, conversation_id: int, limit: int = 20) -> list[dict]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    rows = list((await db.execute(stmt)).scalars().all())
    rows.reverse()
    return [{"role": "user" if m.role == "user" else "model", "content": m.content} for m in rows]
