from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import AssistantSettings
from app.schemas import SettingsUpdate, SettingsOut

router = APIRouter(prefix="/settings", tags=["settings"])

DEFAULT_PROMPT = (
    "You are my personal AI assistant. Understand my background, experience, routine, preferences, "
    "and goals. Use verified personal knowledge. Never invent personal facts."
)

@router.get("", response_model=SettingsOut, dependencies=[Depends(require_owner)])
async def get_settings(db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(AssistantSettings).limit(1))).scalar_one_or_none()
    if row:
        return row
    return SettingsOut(system_prompt=DEFAULT_PROMPT, text_model=settings.gemini_text_model, live_model=settings.gemini_live_model)

@router.put("", response_model=SettingsOut, dependencies=[Depends(require_owner)])
async def update_settings(payload: SettingsUpdate, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(AssistantSettings).limit(1))).scalar_one_or_none()
    if row is None:
        row = AssistantSettings(system_prompt=DEFAULT_PROMPT, text_model=settings.gemini_text_model, live_model=settings.gemini_live_model)
        db.add(row)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value:
            setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return row
