from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import require_owner
from app.db.session import get_db
from app.models.entities import Profile
from app.schemas import ProfileSchema

router = APIRouter(prefix="/profile", tags=["profile"])

@router.get("", response_model=ProfileSchema, dependencies=[Depends(require_owner)])
async def get_profile(db: AsyncSession = Depends(get_db)):
    profile = (await db.execute(select(Profile).limit(1))).scalar_one_or_none()
    return profile or Profile()

@router.put("", response_model=ProfileSchema, dependencies=[Depends(require_owner)])
async def update_profile(payload: ProfileSchema, db: AsyncSession = Depends(get_db)):
    profile = (await db.execute(select(Profile).limit(1))).scalar_one_or_none()
    if profile is None:
        profile = Profile()
        db.add(profile)
    for key, value in payload.model_dump(exclude={"id", "created_at", "updated_at"}, exclude_unset=True).items():
        setattr(profile, key, value)
    await db.commit()
    await db.refresh(profile)
    return profile
