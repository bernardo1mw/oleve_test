from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import List, Optional
import structlog
from datetime import datetime
import json
import asyncio

from app.core.logging import get_logger
from app.models.prompt import Prompt, PromptStatus
from app.services.prompt_service import PromptService
from app.services.websocket_manager import websocket_manager
from app.worker import run_orchestrated_pipeline

logger = get_logger(__name__)
router = APIRouter()

class PromptCreate(BaseModel):
    text: str
    warmup_mode: Optional[str] = "full"  # off, light, full

class PromptResponse(BaseModel):
    id: str
    text: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    task_id: Optional[str] = None

@router.post("/", response_model=PromptResponse)
async def create_prompt(prompt_data: PromptCreate):
    """Create a new prompt and start the agent pipeline asynchronously"""
    try:
        logger.info("Creating new prompt", text=prompt_data.text, warmup_mode=prompt_data.warmup_mode)
        
        # Create prompt in database
        prompt_service = PromptService()
        prompt = await prompt_service.create_prompt(prompt_data)
        
        # Start agent pipeline asynchronously via Celery
        task = run_orchestrated_pipeline.delay(
            prompt_id=str(prompt.id),
            prompt_text=prompt.text,
            warmup_mode=prompt_data.warmup_mode
        )
        
        logger.info("Pipeline started asynchronously", prompt_id=prompt.id, task_id=task.id)
        
        return PromptResponse(
            id=str(prompt.id),
            text=prompt.text,
            status=prompt.status,
            created_at=prompt.created_at,
            updated_at=prompt.updated_at,
            task_id=task.id
        )
        
    except Exception as e:
        logger.error("Failed to create prompt", error=str(e), text=prompt_data.text)
        raise HTTPException(status_code=500, detail=f"Failed to create prompt: {str(e)}")

@router.get("/{prompt_id}", response_model=PromptResponse)
async def get_prompt(prompt_id: str):
    """Get prompt by ID"""
    try:
        prompt_service = PromptService()
        prompt = await prompt_service.get_prompt(prompt_id)
        
        if not prompt:
            raise HTTPException(status_code=404, detail="Prompt not found")
        
        return PromptResponse(
            id=str(prompt.id),
            text=prompt.text,
            status=prompt.status,
            created_at=prompt.created_at,
            updated_at=prompt.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get prompt", error=str(e), prompt_id=prompt_id)
        raise HTTPException(status_code=500, detail=f"Failed to get prompt: {str(e)}")

@router.get("/", response_model=List[PromptResponse])
async def list_prompts(
    skip: int = 0,
    limit: int = 10,
    status: Optional[str] = None
):
    """List prompts with optional filtering"""
    try:
        prompt_service = PromptService()
        prompts = await prompt_service.list_prompts(
            skip=skip,
            limit=limit,
            status=status
        )
        
        return [
            PromptResponse(
                id=str(prompt.id),
                text=prompt.text,
                status=prompt.status,
                created_at=prompt.created_at,
                updated_at=prompt.updated_at
            )
            for prompt in prompts
        ]
        
    except Exception as e:
        logger.error("Failed to list prompts", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to list prompts: {str(e)}")

@router.delete("/{prompt_id}")
async def delete_prompt(prompt_id: str):
    """Delete prompt by ID"""
    try:
        prompt_service = PromptService()
        success = await prompt_service.delete_prompt(prompt_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Prompt not found")
        
        logger.info("Prompt deleted", prompt_id=prompt_id)
        return {"message": "Prompt deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete prompt", error=str(e), prompt_id=prompt_id)
        raise HTTPException(status_code=500, detail=f"Failed to delete prompt: {str(e)}")

@router.get("/{prompt_id}/task-status")
async def get_task_status(prompt_id: str, task_id: str = None):
    """Get the status of a Celery task for a prompt"""
    if not task_id:
        raise HTTPException(status_code=400, detail="task_id is required as query parameter")
    try:
        from app.worker import celery_app
        
        # Get task result
        task_result = celery_app.AsyncResult(task_id)
        
        # Get task info
        task_info = {
            "task_id": task_id,
            "status": task_result.status,
            "prompt_id": prompt_id
        }
        
        # Add result if task is ready
        if task_result.ready():
            if task_result.successful():
                task_info["result"] = task_result.result
            else:
                task_info["error"] = str(task_result.result)
        
        # Add progress info if available
        if hasattr(task_result, 'info') and task_result.info:
            task_info["info"] = task_result.info
        
        return task_info
        
    except Exception as e:
        logger.error("Failed to get task status", error=str(e), prompt_id=prompt_id, task_id=task_id)
        raise HTTPException(status_code=500, detail=f"Failed to get task status: {str(e)}")

@router.websocket("/{prompt_id}/ws")
async def websocket_prompt_progress(websocket: WebSocket, prompt_id: str):
    """WebSocket endpoint for real-time prompt progress"""
    await websocket.accept()
    
    try:
        logger.info("WebSocket connection established for prompt", prompt_id=prompt_id)
        
        # Register this WebSocket connection
        await websocket_manager.connect(prompt_id, websocket)
        
        # Send initial prompt data (with retry logic)
        prompt_service = PromptService()
        prompt = None
        
        # Try to get prompt with retries (in case it's still being created)
        for attempt in range(5):
            prompt = await prompt_service.get_prompt(prompt_id)
            if prompt:
                break
            await asyncio.sleep(1)  # Wait 1 second before retry
        
        if prompt:
            await websocket.send_text(json.dumps({
                "type": "prompt_data",
                "data": {
                    "id": str(prompt.id),
                    "text": prompt.text,
                    "status": prompt.status,
                    "progress": prompt.progress,
                    "created_at": prompt.created_at.isoformat(),
                    "updated_at": prompt.updated_at.isoformat() if prompt.updated_at else None
                }
            }))
        else:
            # Send error message if prompt not found
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": "Prompt not found"
            }))
        
        # Keep connection alive and listen for messages
        while True:
            try:
                # Wait for any message from client (ping/pong)
                data = await websocket.receive_text()
                
                # Echo back for ping/pong
                await websocket.send_text(json.dumps({
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                }))
                
            except WebSocketDisconnect:
                logger.info("WebSocket disconnected for prompt", prompt_id=prompt_id)
                break
                
    except Exception as e:
        logger.error("WebSocket error for prompt", error=str(e), prompt_id=prompt_id)
        
    finally:
        # Clean up connection
        await websocket_manager.disconnect(prompt_id, websocket)
        logger.info("WebSocket connection cleaned up for prompt", prompt_id=prompt_id)
