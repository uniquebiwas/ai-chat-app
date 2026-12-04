import json
from fastapi import WebSocket
from google import genai
from app.core.config import settings

class GeminiLiveSession:
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.client = genai.Client(api_key=settings.google_api_key) if settings.google_api_key else None

    async def run(self):
        if self.client is None:
            await self.websocket.send_text(json.dumps({"type": "error", "message": "GOOGLE_API_KEY is not configured"}))
            return
        if not hasattr(self.client.aio, "live"):
            await self.websocket.send_text(json.dumps({"type": "error", "message": "Installed Google Gen AI SDK does not expose the Live API"}))
            return
        try:
            async with self.client.aio.live.connect(model=settings.gemini_live_model) as session:
                while True:
                    message = await self.websocket.receive()
                    if message["type"] == "websocket.disconnect":
                        break
                    if "text" in message:
                        payload = json.loads(message["text"])
                        if payload.get("type") == "audio" and payload.get("data"):
                            await session.send(
                                {"realtime_input": {"audio": {"mime_type": "audio/pcm", "data": payload["data"]}}}
                            )
                    if "bytes" in message:
                        await session.send(
                            {"realtime_input": {"audio": {"mime_type": "audio/pcm", "data": message["bytes"]}}}
                        )
                    async for response in session.receive():
                        if getattr(response, "data", None):
                            await self.websocket.send_bytes(response.data)
                        text = getattr(response, "text", None)
                        if text:
                            await self.websocket.send_text(json.dumps({"type": "transcript", "text": text}))
        except Exception as exc:
            await self.websocket.send_text(json.dumps({"type": "error", "message": f"Gemini Live unavailable: {exc}"}))
