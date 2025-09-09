from typing import Dict, Set, List
from fastapi import WebSocket
import json
import asyncio
import structlog

from app.core.logging import get_logger

logger = get_logger(__name__)

class WebSocketManager:
    """Gerenciador de conexões WebSocket para progresso em tempo real"""
    
    def __init__(self):
        # Store active connections by session_id
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Store connection info for cleanup
        self.connection_info: Dict[WebSocket, str] = {}
    
    async def connect(self, session_id: str, websocket: WebSocket):
        """Adiciona uma nova conexão WebSocket"""
        try:
            # Initialize set for session if it doesn't exist
            if session_id not in self.active_connections:
                self.active_connections[session_id] = set()
            
            # Add connection to session
            self.active_connections[session_id].add(websocket)
            self.connection_info[websocket] = session_id
            
            logger.info(
                "WebSocket connected",
                session_id=session_id,
                total_connections=len(self.active_connections[session_id])
            )
            
        except Exception as e:
            logger.error("Failed to connect WebSocket", error=str(e), session_id=session_id)
            raise
    
    async def disconnect(self, session_id: str, websocket: WebSocket):
        """Remove uma conexão WebSocket"""
        try:
            # Remove from active connections
            if session_id in self.active_connections:
                self.active_connections[session_id].discard(websocket)
                
                # Clean up empty session
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
            
            # Remove from connection info
            self.connection_info.pop(websocket, None)
            
            logger.info(
                "WebSocket disconnected",
                session_id=session_id,
                remaining_connections=len(self.active_connections.get(session_id, set()))
            )
            
        except Exception as e:
            logger.error("Failed to disconnect WebSocket", error=str(e), session_id=session_id)
    
    async def send_message(self, session_id: str, message: dict):
        """Envia mensagem para todas as conexões de uma sessão"""
        if session_id not in self.active_connections:
            return
        
        disconnected_websockets = set()
        
        for websocket in self.active_connections[session_id]:
            try:
                await websocket.send_text(json.dumps(message))
                logger.debug("Message sent", session_id=session_id, message_type=message.get("type"))
                
            except Exception as e:
                logger.warning("Failed to send message", error=str(e), session_id=session_id)
                disconnected_websockets.add(websocket)
        
        # Clean up disconnected websockets
        for websocket in disconnected_websockets:
            await self.disconnect(session_id, websocket)
    
    async def broadcast_progress(self, session_id: str, stage: str, status: str, message: str, **kwargs):
        """Envia atualização de progresso para uma sessão"""
        progress_message = {
            "type": "progress_update",
            "session_id": session_id,
            "stage": stage,
            "status": status,
            "message": message,
            "timestamp": asyncio.get_event_loop().time(),
            **kwargs
        }
        
        await self.send_message(session_id, progress_message)
    
    async def broadcast_session_data(self, session_id: str, session_data: dict):
        """Envia dados de sessão para uma sessão"""
        session_message = {
            "type": "session_data",
            "session_id": session_id,
            "data": session_data,
            "timestamp": asyncio.get_event_loop().time()
        }
        
        await self.send_message(session_id, session_message)
    
    async def send_progress_update(
        self, 
        prompt_id: str, 
        stage: str, 
        message: str, 
        progress: int, 
        data: dict = None
    ):
        """Envia atualização de progresso específica para um prompt"""
        try:
            # Create progress update message
            progress_message = {
                "type": "prompt_progress",
                "prompt_id": prompt_id,
                "stage": stage,
                "message": message,
                "progress": progress,
                "data": data or {},
                "timestamp": asyncio.get_event_loop().time()
            }
            
            # Send to all active connections (broadcast to all sessions)
            # In a real implementation, you might want to track which sessions
            # are interested in which prompts
            for session_id, connections in self.active_connections.items():
                for websocket in connections:
                    try:
                        await websocket.send_text(json.dumps(progress_message))
                    except Exception as e:
                        logger.warning("Failed to send progress update", error=str(e), prompt_id=prompt_id)
                        continue
            
            logger.info(
                "Progress update sent",
                prompt_id=prompt_id,
                stage=stage,
                progress=progress,
                message=message
            )
            
        except Exception as e:
            logger.error("Failed to send progress update", error=str(e), prompt_id=prompt_id)
    
    async def broadcast_error(self, session_id: str, error_message: str, error_code: str = None):
        """Envia mensagem de erro para uma sessão"""
        error_message_data = {
            "type": "error",
            "session_id": session_id,
            "error": error_message,
            "error_code": error_code,
            "timestamp": asyncio.get_event_loop().time()
        }
        
        await self.send_message(session_id, error_message_data)
    
    async def broadcast_completion(self, session_id: str, completion_data: dict):
        """Envia mensagem de conclusão para uma sessão"""
        completion_message = {
            "type": "completion",
            "session_id": session_id,
            "data": completion_data,
            "timestamp": asyncio.get_event_loop().time()
        }
        
        await self.send_message(session_id, completion_message)
    
    def get_active_connections_count(self, session_id: str = None) -> int:
        """Obtém o número de conexões ativas"""
        if session_id:
            return len(self.active_connections.get(session_id, set()))
        else:
            return sum(len(connections) for connections in self.active_connections.values())
    
    def get_active_sessions(self) -> List[str]:
        """Obtém lista de sessões com conexões ativas"""
        return list(self.active_connections.keys())
    
    async def cleanup_inactive_connections(self):
        """Limpa conexões inativas"""
        try:
            sessions_to_remove = []
            
            for session_id, connections in self.active_connections.items():
                active_connections = set()
                
                for websocket in connections:
                    try:
                        # Try to send a ping
                        await websocket.send_text(json.dumps({"type": "ping"}))
                        active_connections.add(websocket)
                    except:
                        # Connection is dead, remove it
                        self.connection_info.pop(websocket, None)
                
                # Update active connections
                if active_connections:
                    self.active_connections[session_id] = active_connections
                else:
                    sessions_to_remove.append(session_id)
            
            # Remove empty sessions
            for session_id in sessions_to_remove:
                del self.active_connections[session_id]
            
            if sessions_to_remove:
                logger.info("Cleaned up inactive connections", removed_sessions=sessions_to_remove)
                
        except Exception as e:
            logger.error("Failed to cleanup inactive connections", error=str(e))

# Global WebSocket manager instance
websocket_manager = WebSocketManager()
