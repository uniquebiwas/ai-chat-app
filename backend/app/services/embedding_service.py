from google import genai
from google.genai import types
from app.core.config import settings

class EmbeddingService:
    def __init__(self):
        self.client = genai.Client(api_key=settings.google_api_key) if settings.google_api_key else None

    async def embed(self, text: str) -> list[float]:
        if self.client is None:
            raise RuntimeError("GOOGLE_API_KEY is not configured")
        result = await self.client.aio.models.embed_content(
            model=settings.gemini_embedding_model,
            contents=[text],
            config=types.EmbedContentConfig(output_dimensionality=settings.embedding_dimensions),
        )
        values = result.embeddings[0].values
        if len(values) != settings.embedding_dimensions:
            raise RuntimeError(
                f"Embedding dimension mismatch: expected {settings.embedding_dimensions}, got {len(values)}"
            )
        return values
