from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum
from bson import ObjectId

class PinStatus(str, Enum):
    APPROVED = "approved"
    DISQUALIFIED = "disqualified"

class Pin(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    prompt_id: str = Field(..., description="ID do prompt relacionado")
    image_url: str = Field(..., description="URL da imagem")
    pin_url: str = Field(..., description="URL do pin no Pinterest")
    title: str = Field(..., description="Título do pin")
    description: str = Field("", description="Descrição do pin")
    match_score: float = Field(..., ge=0.0, le=1.0, description="Score de compatibilidade (0-1)")
    status: PinStatus = Field(..., description="Status de aprovação")
    ai_explanation: str = Field("", description="Explicação da IA para o score")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadados adicionais")
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }

class PinCreate(BaseModel):
    prompt_id: str
    image_url: str
    pin_url: str
    title: str
    description: str = ""
    match_score: float
    status: PinStatus
    ai_explanation: str = ""
    metadata: Dict[str, Any] = {}

class PinUpdate(BaseModel):
    match_score: Optional[float] = None
    status: Optional[PinStatus] = None
    ai_explanation: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
