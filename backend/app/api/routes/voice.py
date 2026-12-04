from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.security import require_owner
from app.services.gemini_live_service import GeminiLiveSession

router = APIRouter(prefix="/voice", tags=["voice"])

@router.websocket("/ws")
async def voice_socket(websocket: WebSocket):
    await websocket.accept()
    try:
        await GeminiLiveSession(websocket).run()
    except WebSocketDisconnect:
        return
