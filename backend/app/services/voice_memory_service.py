import re
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.entities import Memory

NEPAL_TIMEZONE = ZoneInfo("Asia/Kathmandu")


def nepal_today() -> date:
    return datetime.now(NEPAL_TIMEZONE).date()


def local_day_utc_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=NEPAL_TIMEZONE)
    end = start + timedelta(days=1)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def relative_day_in_query(query: str, today: date | None = None) -> date | None:
    normalized = query.casefold()
    current_day = today or nepal_today()
    if re.search(
        r"\b(yesterday|last night|hijo)\b|(?<!\w)हिजो(?:को|का|मै|राति)?(?!\w)",
        normalized,
    ):
        return current_day - timedelta(days=1)
    if re.search(r"\b(tomorrow|bholi)\b|(?<!\w)भोलि(?!\w)", normalized):
        return current_day + timedelta(days=1)
    if re.search(
        r"\b(today|this morning|this afternoon|this evening|tonight|aaj|aaja)\b"
        r"|(?<!\w)आज(?:को|का|ै|बिहान|दिउँसो|साँझ|राति)?(?!\w)",
        normalized,
    ):
        return current_day
    return None


def merge_transcription(current: str, segment: str) -> str:
    segment = segment.strip()
    if not segment:
        return current
    if not current or segment.startswith(current):
        return segment
    if current.startswith(segment) or current.endswith(segment):
        return current
    current_words = current.split()
    segment_words = segment.split()
    for overlap in range(min(len(current_words), len(segment_words)), 0, -1):
        if current_words[-overlap:] == segment_words[:overlap]:
            return " ".join(current_words + segment_words[overlap:])
    return f"{current} {segment}"

def classify_daily_update(text: str) -> str:
    normalized = text.casefold()
    if any(term in normalized for term in (
        "tomorrow", "next week", "next month", "plan to", "planning to",
        "i will", "i'll ", "going to", "intend to", "my goal",
    )):
        return "Plans"
    if any(term in normalized for term in (
        "i'm into", "i am into", "i enjoy", "i like", "my hobby",
        "interested in", "i love",
    )):
        return "Interests"
    return "Daily Updates"

def explicit_memory_command(text: str) -> str | None:
    normalized = text.strip()
    lowered = normalized.casefold()
    prefixes = (
        "remember that ",
        "remember ",
        "save this ",
        "save that ",
        "note that ",
        "log this ",
        "add this to my memory ",
    )
    for prefix in prefixes:
        if lowered.startswith(prefix):
            content = normalized[len(prefix):].strip(" .")
            return content or None
    return None

async def save_voice_memory(content: str, mode: str) -> tuple[Memory, bool]:
    category = classify_daily_update(content) if mode == "daily_update" else "Personal Notes"
    source = f"voice:{mode}"
    day_start, next_day_start = local_day_utc_bounds(nepal_today())
    async with SessionLocal() as db:
        existing = await db.scalar(
            select(Memory).where(
                Memory.content == content,
                Memory.source == source,
                Memory.created_at >= day_start,
                Memory.created_at < next_day_start,
            ).limit(1)
        )
        if existing:
            return existing, False
        memory = Memory(
            category=category,
            content=content,
            source=source,
            importance=5,
            confirmed=True,
            permanent=True,
        )
        db.add(memory)
        await db.commit()
        await db.refresh(memory)
        return memory, True
