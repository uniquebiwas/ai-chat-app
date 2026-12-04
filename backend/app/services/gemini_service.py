import asyncio
from google import genai
from google.genai import types
from app.core.config import settings

class GeminiService:
    def __init__(self):
        self.client = genai.Client(api_key=settings.google_api_key) if settings.google_api_key else None

    async def generate(self, system_prompt: str, messages: list[dict]) -> str:
        if self.client is None:
            raise RuntimeError("GOOGLE_API_KEY is not configured")
        contents = [types.Content(role=m["role"], parts=[types.Part(text=m["content"])]) for m in messages]
        result = await self.client.aio.models.generate_content(
            model=settings.gemini_text_model,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=system_prompt),
        )
        return result.text or ""

    async def generate_with_retry(self, system_prompt: str, messages: list[dict], attempts: int = 3) -> str:
        for attempt in range(attempts):
            try:
                return await self.generate(system_prompt, messages)
            except Exception as exc:
                if attempt == attempts - 1:
                    raise
                await asyncio.sleep(1 * (attempt + 1))
