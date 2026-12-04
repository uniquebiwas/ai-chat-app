import base64
import json
from fastapi import WebSocket
from google import genai
from google.genai import types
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
            config = types.LiveConnectConfig(response_modalities=["AUDIO"])
            async with self.client.aio.live.connect(model=settings.gemini_live_model, config=config) as session:
                while True:
                    message = await self.websocket.receive()
                    if message["type"] == "websocket.disconnect":
                        break
                    if "text" in message:
                        payload = json.loads(message["text"])
                        if payload.get("type") == "audio" and payload.get("data"):
                            await session.send_realtime_input(
                                audio=types.Blob(
                                    data=base64.b64decode(payload["data"]),
                                    mime_type="audio/pcm;rate=16000",
                                )
                            )
                    if "bytes" in message:
                        await session.send_realtime_input(
                            audio=types.Blob(
                                data=message["bytes"],
                                mime_type="audio/pcm;rate=16000",
                            )
                        )
                    async for response in session.receive():
                        server_content = getattr(response, "server_content", None)
                        if not server_content:
                            continue
                        input_transcription = getattr(server_content, "input_transcription", None)
                        if input_transcription and getattr(input_transcription, "text", None):
                            await self.websocket.send_text(json.dumps({"type": "input_transcript", "text": input_transcription.text}))
                        output_transcription = getattr(server_content, "output_transcription", None)
                        if output_transcription and getattr(output_transcription, "text", None):
                            await self.websocket.send_text(json.dumps({"type": "transcript", "text": output_transcription.text}))
                        model_turn = getattr(server_content, "model_turn", None)
                        if model_turn:
                            for part in getattr(model_turn, "parts", []) or []:
                                inline_data = getattr(part, "inline_data", None)
                                if inline_data and getattr(inline_data, "data", None):
                                    await self.websocket.send_bytes(inline_data.data)
        except Exception as exc:
            await self.websocket.send_text(json.dumps({"type": "error", "message": f"Gemini Live unavailable: {exc}"}))
