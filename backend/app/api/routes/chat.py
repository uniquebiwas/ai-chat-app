from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import Message
from app.schemas import ChatRequest, ChatResponse
from app.services.conversation_service import get_or_create_conversation, recent_messages
from app.services.gemini_service import GeminiService
from app.services.rag_service import RagService

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("", response_model=ChatResponse, dependencies=[Depends(require_owner)])
async def chat(payload: ChatRequest, db: AsyncSession = Depends(get_db)):
    conversation = await get_or_create_conversation(db, payload.conversation_id)
    conversation.title = payload.message[:70] if conversation.title == "New conversation" else conversation.title
    db.add(Message(conversation_id=conversation.id, role="user", content=payload.message))
    chunks, personal = await RagService().retrieve(db, payload.message)
    history = await recent_messages(db, conversation.id)
    context = "\n\n".join([
        "Verified personal knowledge:",
        *personal,
        "Relevant uploaded document passages:",
        *chunks,
    ])
    system_prompt = (
        "You are a personal AI assistant. Use the supplied verified personal knowledge and uploaded documents. "
        "Never invent personal facts. If information is missing, say honestly that you do not know. "
        "Cite document filenames or knowledge sources when available."
    )
    answer = await GeminiService().generate_with_retry(system_prompt, history + [
        {"role": "user", "content": f"{context}\n\nQuestion: {payload.message}"},
    ])
    db.add(Message(conversation_id=conversation.id, role="assistant", content=answer, modality="text"))
    await db.commit()
    return ChatResponse(conversation_id=conversation.id, response=answer, sources=chunks)
