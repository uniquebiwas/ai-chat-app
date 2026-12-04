from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.entities import DocumentChunk, Knowledge, Memory
from app.services.embedding_service import EmbeddingService

class RagService:
    def __init__(self):
        self.embeddings = EmbeddingService()

    async def retrieve(self, db: AsyncSession, query: str) -> tuple[list[str], list[str]]:
        vector = await self.embeddings.embed(query)
        distance = DocumentChunk.embedding.cosine_distance(vector)
        stmt = (
            select(DocumentChunk.content)
            .order_by(distance)
            .limit(settings.top_k)
        )
        rows = (await db.execute(stmt)).scalars().all()
        knowledge = (await db.execute(select(Knowledge.content).limit(settings.top_k))).scalars().all()
        memories = (await db.execute(select(Memory.content).where(Memory.confirmed.is_(True)).limit(settings.top_k))).scalars().all()
        return list(rows), list(knowledge) + list(memories)
