from datetime import datetime
from pydantic import BaseModel, Field

class ProfileSchema(BaseModel):
    id: int | None = None
    full_name: str | None = None
    preferred_name: str | None = None
    location: str | None = None
    introduction: str | None = None
    professional_title: str | None = None
    organization: str | None = None
    professional_summary: str | None = None
    work_experience: str | None = None
    skills: str | None = None
    education: str | None = None
    certifications: str | None = None
    communication_preferences: str | None = None
    preferred_language: str | None = "English"
    additional_notes: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = {"from_attributes": True}

class KnowledgeCreate(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    source: str | None = None
    provenance: str | None = None
    confidence: float = Field(default=1.0, ge=0, le=1)
class KnowledgeUpdate(KnowledgeCreate): pass
class KnowledgeOut(KnowledgeCreate):
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class MemoryCreate(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1)
    source: str | None = None
    importance: int = Field(default=5, ge=1, le=10)
    confirmed: bool = False
    permanent: bool = True
class MemoryUpdate(MemoryCreate): pass
class MemoryOut(MemoryCreate):
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class ConversationOut(BaseModel):
    id: int
    title: str
    summary: str | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    modality: str
    created_at: datetime
    model_config = {"from_attributes": True}

class ConversationDetail(ConversationOut):
    messages: list[MessageOut] = []

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: int | None = None

class ChatResponse(BaseModel):
    conversation_id: int
    response: str
    sources: list[str] = []

class DocumentOut(BaseModel):
    id: int
    filename: str
    content_type: str
    size_bytes: int
    status: str
    extraction_method: str | None
    error: str | None
    page_count: int | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class SettingsUpdate(BaseModel):
    system_prompt: str | None = None
    text_model: str | None = None
    live_model: str | None = None
class SettingsOut(BaseModel):
    system_prompt: str
    text_model: str
    live_model: str
