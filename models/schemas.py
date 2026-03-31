from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any, Dict
from datetime import datetime
from uuid import UUID
from enum import Enum

# --- Strict Enums Matching SQL ---
class JobStatusEnum(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"

class RoleEnum(str, Enum):
    user = "user"
    assistant = "assistant"
    tool = "tool" # Required for Anthropic tool returns

class MemoryCategoryEnum(str, Enum):
    general = "general"
    decision = "decision"
    constraint = "constraint"
    persona = "persona"
    context = "context"
    summary = "summary"

# --- Projects ---
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    goals: List[str] = Field(default_factory=list)
    tech_stack: List[str] = Field(default_factory=list)
    reference_links: Any = Field(default_factory=list) # JSONB in DB
    tags: List[str] = Field(default_factory=list)

class ProjectDB(ProjectCreate):
    id: UUID
    status: str
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Conversations (New to match your SQL) ---
class ConversationCreate(BaseModel):
    project_id: UUID
    title: Optional[str] = None

class ConversationDB(ConversationCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Messages ---
class MessageCreate(BaseModel):
    conversation_id: UUID
    project_id: UUID
    role: RoleEnum
    content: Any # Essential: Accepts strings OR lists of Anthropic tool blocks
    
class MessageDB(MessageCreate):
    id: UUID
    image_id: Optional[UUID] = None
    token_count: Optional[int] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Images ---
class ImageCreate(BaseModel):
    project_id: UUID
    conversation_id: Optional[UUID] = None
    message_id: Optional[UUID] = None
    prompt: str
    url: Optional[str] = None
    generation_api: Optional[str] = "mock"

class ImageDB(ImageCreate):
    id: UUID
    analysis: Optional[Dict[str, Any]] = None # Gemini JSON results
    analysed_at: Optional[datetime] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Project Memories ---
class ProjectMemoryCreate(BaseModel):
    project_id: UUID
    key: str
    value: str
    category: MemoryCategoryEnum = MemoryCategoryEnum.general
    source: str = "chat"

class ProjectMemoryDB(ProjectMemoryCreate):
    id: UUID
    version: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Agent Jobs ---
class AgentJobCreate(BaseModel):
    project_id: UUID
    agent_type: str = "brief_organiser"
    status: JobStatusEnum = JobStatusEnum.pending
    triggered_by: str = "api"
    input: Dict[str, Any] = Field(default_factory=dict)

class AgentJobDB(AgentJobCreate):
    id: UUID
    output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

