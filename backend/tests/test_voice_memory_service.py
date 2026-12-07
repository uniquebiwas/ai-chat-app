from datetime import date, datetime, timezone

from app.services.voice_memory_service import (
    classify_daily_update,
    explicit_memory_command,
    local_day_utc_bounds,
    merge_transcription,
    relative_day_in_query,
)

def test_merge_transcription_handles_cumulative_and_incremental_segments():
    assert merge_transcription("I went", "I went to school") == "I went to school"
    assert merge_transcription("I went", "to school") == "I went to school"
    assert merge_transcription("I went", "I went") == "I went"

def test_classify_daily_update_separates_plans_interests_and_daily_notes():
    assert classify_daily_update("I am planning to study tomorrow") == "Plans"
    assert classify_daily_update("I am into hiking") == "Interests"
    assert classify_daily_update("I finished my work today") == "Daily Updates"

def test_explicit_memory_command_requires_a_supported_prefix():
    assert explicit_memory_command("Remember that I prefer tea.") == "I prefer tea"
    assert explicit_memory_command("Hello, how are you?") is None

def test_relative_day_queries_use_nepali_and_english_dates():
    today = date(2026, 12, 7)
    assert relative_day_in_query("what happened today?", today) == today
    assert relative_day_in_query("आज के भयो?", today) == today
    assert relative_day_in_query("आज बिहान के भयो?", today) == today
    assert relative_day_in_query("aaja k bho?", today) == today
    assert relative_day_in_query("हिजोको योजना के थियो?", today) == date(2026, 12, 6)
    assert relative_day_in_query("what happened yesterday?", today) == date(2026, 12, 6)
    assert relative_day_in_query("what is my favorite food?", today) is None

def test_nepal_local_day_bounds_convert_to_utc():
    start, end = local_day_utc_bounds(date(2026, 12, 7))
    assert start == datetime(2026, 12, 6, 18, 15, tzinfo=timezone.utc)
    assert end == datetime(2026, 12, 7, 18, 15, tzinfo=timezone.utc)
