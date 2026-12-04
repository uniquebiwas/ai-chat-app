import pytest
from app.services.document_service import chunk_text

@pytest.mark.asyncio
async def test_chunking_empty_input():
    assert chunk_text("", 100, 20) == []
