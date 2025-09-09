from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import structlog
from datetime import datetime

from app.core.logging import get_logger
from app.models.pin import Pin, PinStatus
from app.services.pin_service import PinService

logger = get_logger(__name__)
router = APIRouter()

class PinResponse(BaseModel):
    id: str
    prompt_id: str
    image_url: str
    pin_url: str
    title: str
    description: str
    match_score: float
    status: str
    ai_explanation: str
    metadata: dict

@router.get("/prompt/{prompt_id}", response_model=List[PinResponse])
async def get_pins_by_prompt(
    prompt_id: str,
    status: Optional[str] = Query(None, description="Filter by status: approved, disqualified"),
    min_score: Optional[float] = Query(None, description="Minimum match score"),
    max_score: Optional[float] = Query(None, description="Maximum match score"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Number of records to return"),
    sort_by: str = Query("match_score", description="Sort by: match_score, created_at"),
    sort_order: str = Query("desc", description="Sort order: asc, desc")
):
    """Get pins for a prompt with filtering and pagination"""
    try:
        pin_service = PinService()
        pins = await pin_service.get_pins_by_prompt(
            prompt_id=prompt_id,
            status=status,
            min_score=min_score,
            max_score=max_score,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return [
            PinResponse(
                id=str(pin.id),
                prompt_id=str(pin.prompt_id),
                image_url=pin.image_url,
                pin_url=pin.pin_url,
                title=pin.title,
                description=pin.description,
                match_score=pin.match_score,
                status=pin.status,
                ai_explanation=pin.ai_explanation,
                metadata=pin.metadata
            )
            for pin in pins
        ]
        
    except Exception as e:
        logger.error("Failed to get pins by prompt", error=str(e), prompt_id=prompt_id)
        raise HTTPException(status_code=500, detail=f"Failed to get pins: {str(e)}")

@router.get("/{pin_id}", response_model=PinResponse)
async def get_pin(pin_id: str):
    """Get pin by ID"""
    try:
        pin_service = PinService()
        pin = await pin_service.get_pin(pin_id)
        
        if not pin:
            raise HTTPException(status_code=404, detail="Pin not found")
        
        return PinResponse(
            id=str(pin.id),
            prompt_id=str(pin.prompt_id),
            image_url=pin.image_url,
            pin_url=pin.pin_url,
            title=pin.title,
            description=pin.description,
            match_score=pin.match_score,
            status=pin.status,
            ai_explanation=pin.ai_explanation,
            metadata=pin.metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get pin", error=str(e), pin_id=pin_id)
        raise HTTPException(status_code=500, detail=f"Failed to get pin: {str(e)}")

@router.get("/prompt/{prompt_id}/stats")
async def get_pin_stats(prompt_id: str):
    """Get statistics for pins of a prompt"""
    try:
        pin_service = PinService()
        stats = await pin_service.get_pin_stats(prompt_id)
        
        return {
            "prompt_id": prompt_id,
            "total_pins": stats["total_pins"],
            "approved_pins": stats["approved_pins"],
            "disqualified_pins": stats["disqualified_pins"],
            "average_score": stats["average_score"],
            "min_score": stats["min_score"],
            "max_score": stats["max_score"],
            "score_distribution": stats["score_distribution"]
        }
        
    except Exception as e:
        logger.error("Failed to get pin stats", error=str(e), prompt_id=prompt_id)
        raise HTTPException(status_code=500, detail=f"Failed to get pin stats: {str(e)}")

@router.get("/prompt/{prompt_id}/approved", response_model=List[PinResponse])
async def get_approved_pins(
    prompt_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """Get only approved pins for a prompt"""
    return await get_pins_by_prompt(
        prompt_id=prompt_id,
        status="approved",
        skip=skip,
        limit=limit
    )

@router.get("/prompt/{prompt_id}/disqualified", response_model=List[PinResponse])
async def get_disqualified_pins(
    prompt_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """Get only disqualified pins for a prompt"""
    return await get_pins_by_prompt(
        prompt_id=prompt_id,
        status="disqualified",
        skip=skip,
        limit=limit
    )
