from fastapi import APIRouter
from sqlalchemy import text
from app.db.session import engine

router = APIRouter(prefix="/health", tags=["health"])

@router.get("")
async def health():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    return {"status": "ok" if database == "ok" else "degraded", "database": database}
