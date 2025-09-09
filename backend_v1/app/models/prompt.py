from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum
from bson import ObjectId

class PromptStatus(str, Enum):
    PENDING = "pending"
    WARMUP_IN_PROGRESS = "warmup_in_progress"
    WARMUP_COMPLETED = "warmup_completed"
    SCRAPING_IN_PROGRESS = "scraping_in_progress"
    SCRAPING_COMPLETED = "scraping_completed"
    VALIDATION_IN_PROGRESS = "validation_in_progress"
    VALIDATION_COMPLETED = "validation_completed"
    COMPLETED = "completed"
    ERROR = "error"

class Prompt(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    text: str = Field(..., description="Texto do prompt visual")
    warmup_mode: str = Field("full", description="Modo de warm-up: off, light, full")
    status: PromptStatus = Field(PromptStatus.PENDING, description="Status do prompt")
    progress: Optional[dict] = Field(default_factory=dict, description="Progresso detalhado dos estágios")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }

class PromptCreate(BaseModel):
    text: str
    warmup_mode: str = "full"

class PromptUpdate(BaseModel):
    status: Optional[PromptStatus] = None
    progress: Optional[dict] = None
    updated_at: Optional[datetime] = None
