import httpx
from app.core.config import settings

async def extract_with_tika(file_bytes: bytes, filename: str, content_type: str) -> str:
    headers = {"Accept": "text/plain", "Content-Type": content_type or "application/octet-stream"}
    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.put(f"{settings.tika_url}/tika", content=file_bytes, headers=headers)
        response.raise_for_status()
        return response.text
