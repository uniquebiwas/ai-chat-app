from sqlalchemy import select
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.entities import Document, DocumentChunk, Knowledge, Memory, Profile
from app.services.embedding_service import EmbeddingService
from app.services.voice_memory_service import (
    NEPAL_TIMEZONE,
    local_day_utc_bounds,
    relative_day_in_query,
)

class VoiceKnowledgeService:
    async def owner_name(self) -> str | None:
        async with SessionLocal() as db:
            profile = (await db.execute(select(Profile).limit(1))).scalar_one_or_none()
            if not profile:
                return None
            return profile.preferred_name or profile.full_name

    async def search(self, query: str) -> str:
        vector = await EmbeddingService().embed(query)
        distance = DocumentChunk.embedding.cosine_distance(vector)
        requested_day = relative_day_in_query(query)
        async with SessionLocal() as db:
            rows = (
                await db.execute(
                    select(
                        Document.filename,
                        DocumentChunk.content,
                        distance.label("distance"),
                    )
                    .join(Document, Document.id == DocumentChunk.document_id)
                    .where(
                        Document.status == "indexed",
                        DocumentChunk.embedding.is_not(None),
                    )
                    .order_by(distance)
                    .limit(settings.top_k)
                )
            ).all()
            facts = (
                await db.execute(
                    select(Knowledge)
                    .order_by(Knowledge.updated_at.desc())
                    .limit(12)
                )
            ).scalars().all()
            memory_query = (
                select(Memory)
                .where(Memory.confirmed.is_(True))
                .order_by(Memory.updated_at.desc())
            )
            if requested_day:
                day_start, next_day_start = local_day_utc_bounds(requested_day)
                memory_query = memory_query.where(
                    Memory.created_at >= day_start,
                    Memory.created_at < next_day_start,
                )
            else:
                memory_query = memory_query.limit(12)
            memories = (await db.execute(memory_query)).scalars().all()
            profile = (await db.execute(select(Profile).limit(1))).scalar_one_or_none()

        results: list[str] = []
        if profile:
            values = [
                f"{label}: {value}"
                for label, value in (
                    ("Name", profile.preferred_name or profile.full_name),
                    ("Location", profile.location),
                    ("Introduction", profile.introduction),
                    ("Professional title", profile.professional_title),
                    ("Organization", profile.organization),
                    ("Professional summary", profile.professional_summary),
                    ("Work experience", profile.work_experience),
                    ("Skills", profile.skills),
                    ("Education", profile.education),
                    ("Certifications", profile.certifications),
                    ("Preferences", profile.communication_preferences),
                    ("Additional notes", profile.additional_notes),
                )
                if value
            ]
            if values:
                results.append("[Profile]\n" + "\n".join(values))

        for fact in facts:
            source = f"; source: {fact.source}" if fact.source else ""
            results.append(f"[Knowledge: {fact.category} / {fact.title}{source}]\n{fact.content}")
        for memory in memories:
            memory_date = memory.created_at.astimezone(NEPAL_TIMEZONE).date().isoformat()
            results.append(
                f"[Memory: {memory.category}; local date: {memory_date}]\n{memory.content}"
            )
        for filename, content, distance_value in rows:
            similarity = 1 - float(distance_value)
            if similarity >= settings.similarity_threshold:
                results.append(f"[Document: {filename}; similarity: {similarity:.2f}]\n{content}")

        if not results:
            return "No matching information is saved in the personal knowledge base."
        return "\n\n".join(results)[:16000]
