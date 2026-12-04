from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import text
from app.core.config import settings
from app.core.security import create_access_token
from app.db.session import engine
from app.db.base import Base
from app.api.routes import profile, knowledge, documents, memories, conversations, chat, dashboard, settings as settings_routes, voice, health

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(profile.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(memories.router, prefix="/api/v1")
app.include_router(conversations.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(settings_routes.router, prefix="/api/v1")
app.include_router(voice.router, prefix="/api/v1")

class LoginRequest(BaseModel):
    password: str

@app.post("/api/v1/auth/login")
async def login(payload: LoginRequest):
    if not settings.owner_password:
        return {"access_token": create_access_token(), "disabled": True}
    if settings.owner_password != payload.password:
        raise HTTPException(status_code=401, detail="Incorrect password")
    return {"access_token": create_access_token()}
