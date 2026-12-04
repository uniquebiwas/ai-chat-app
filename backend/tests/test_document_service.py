from app.services.document_service import clean_text, chunk_text

def test_clean_text_normalizes_whitespace():
    assert clean_text("  Hello\r\n\r\n\r\nworld  ") == "Hello\n\nworld"

def test_chunk_text_respects_configured_size():
    text = "A" * 250
    chunks = chunk_text(text, 100, 20)
    assert chunks
    assert all(len(chunk) <= 100 for chunk in chunks)
