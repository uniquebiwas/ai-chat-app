from typing import Literal
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.gemini_live_service import GeminiLiveSession

router = APIRouter(prefix="/voice", tags=["voice"])

@router.websocket("/ws")
async def voice_socket(
    websocket: WebSocket,
    mode: Literal["personal", "daily_update", "visitor"] = "personal",
):
    await websocket.accept()
    try:
        await GeminiLiveSession(websocket, mode=mode).run()
    except WebSocketDisconnect:
        return
