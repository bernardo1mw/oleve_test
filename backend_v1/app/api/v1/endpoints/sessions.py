from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import List, Optional
import structlog
from datetime import datetime
import json

from app.core.logging import get_logger
from app.models.session import Session, SessionStage, SessionStatus
from app.services.session_service import SessionService
from app.services.websocket_manager import WebSocketManager

logger = get_logger(__name__)
router = APIRouter()

class SessionResponse(BaseModel):
    id: str
    prompt_id: str
    stage: str
    status: str
    timestamp: datetime
    log: List[str]

@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """Get session by ID"""
    try:
        session_service = SessionService()
        session = await session_service.get_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return SessionResponse(
            id=str(session.id),
            prompt_id=str(session.prompt_id),
            stage=session.stage,
            status=session.status,
            timestamp=session.timestamp,
            log=session.log
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get session", error=str(e), session_id=session_id)
        raise HTTPException(status_code=500, detail=f"Failed to get session: {str(e)}")

@router.get("/prompt/{prompt_id}", response_model=List[SessionResponse])
async def get_sessions_by_prompt(prompt_id: str):
    """Get all sessions for a prompt"""
    try:
        session_service = SessionService()
        sessions = await session_service.get_sessions_by_prompt(prompt_id)
        
        return [
            SessionResponse(
                id=str(session.id),
                prompt_id=str(session.prompt_id),
                stage=session.stage,
                status=session.status,
                timestamp=session.timestamp,
                log=session.log
            )
            for session in sessions
        ]
        
    except Exception as e:
        logger.error("Failed to get sessions by prompt", error=str(e), prompt_id=prompt_id)
        raise HTTPException(status_code=500, detail=f"Failed to get sessions: {str(e)}")

@router.websocket("/{session_id}/stream")
async def websocket_session_stream(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time session progress"""
    await websocket.accept()
    
    try:
        logger.info("WebSocket connection established", session_id=session_id)
        
        # Register this WebSocket connection
        ws_manager = WebSocketManager()
        await ws_manager.connect(session_id, websocket)
        
        # Send initial session data
        session_service = SessionService()
        session = await session_service.get_session(session_id)
        
        if session:
            await websocket.send_text(json.dumps({
                "type": "session_data",
                "data": {
                    "id": str(session.id),
                    "prompt_id": str(session.prompt_id),
                    "stage": session.stage,
                    "status": session.status,
                    "timestamp": session.timestamp.isoformat(),
                    "log": session.log
                }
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
                logger.info("WebSocket disconnected", session_id=session_id)
                break
                
    except Exception as e:
        logger.error("WebSocket error", error=str(e), session_id=session_id)
        
    finally:
        # Clean up connection
        ws_manager = WebSocketManager()
        await ws_manager.disconnect(session_id, websocket)
        logger.info("WebSocket connection cleaned up", session_id=session_id)

@router.get("/{session_id}/logs")
async def get_session_logs(session_id: str, limit: int = 100):
    """Get session logs with optional limit"""
    try:
        session_service = SessionService()
        session = await session_service.get_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Return logs with limit
        logs = session.log[-limit:] if limit > 0 else session.log
        
        return {
            "session_id": session_id,
            "total_logs": len(session.log),
            "returned_logs": len(logs),
            "logs": logs
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get session logs", error=str(e), session_id=session_id)
        raise HTTPException(status_code=500, detail=f"Failed to get session logs: {str(e)}")
