from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
from bson import ObjectId

class SessionStage(str, Enum):
    WARMUP = "warmup"
    SCRAPING = "scraping"
    VALIDATION = "validation"
    COMPLETED = "completed"

class SessionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"

class Session(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    prompt_id: str = Field(..., description="ID do prompt relacionado")
    stage: SessionStage = Field(..., description="Estágio atual da execução")
    status: SessionStatus = Field(SessionStatus.PENDING, description="Status da sessão")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    log: List[str] = Field(default_factory=list, description="Logs da execução")
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }

class SessionCreate(BaseModel):
    prompt_id: str
    stage: SessionStage

class SessionUpdate(BaseModel):
    status: Optional[SessionStatus] = None
    log: Optional[List[str]] = None
