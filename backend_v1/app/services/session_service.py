from typing import List, Optional
from datetime import datetime
from bson import ObjectId
import structlog

from app.core.database import get_sessions_collection
from app.models.session import Session, SessionCreate, SessionUpdate, SessionStage, SessionStatus
from app.core.logging import get_logger

logger = get_logger(__name__)

class SessionService:
    """Serviço para gerenciamento de sessões"""
    
    def __init__(self):
        self.collection = get_sessions_collection()
    
    async def create_session(self, session_data: SessionCreate) -> Session:
        """Cria uma nova sessão"""
        try:
            session_dict = {
                "prompt_id": session_data.prompt_id,
                "stage": session_data.stage,
                "status": SessionStatus.PENDING,
                "timestamp": datetime.utcnow(),
                "log": []
            }
            
            result = await self.collection.insert_one(session_dict)
            session_dict["_id"] = result.inserted_id
            
            logger.info(
                "Session created",
                session_id=str(result.inserted_id),
                prompt_id=session_data.prompt_id,
                stage=session_data.stage
            )
            
            return Session(**session_dict)
            
        except Exception as e:
            logger.error("Failed to create session", error=str(e))
            raise
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """Obtém uma sessão por ID"""
        try:
            if not ObjectId.is_valid(session_id):
                return None
            
            session_dict = await self.collection.find_one({"_id": ObjectId(session_id)})
            
            if not session_dict:
                return None
            
            return Session(**session_dict)
            
        except Exception as e:
            logger.error("Failed to get session", error=str(e), session_id=session_id)
            raise
    
    async def get_sessions_by_prompt(self, prompt_id: str) -> List[Session]:
        """Obtém todas as sessões de um prompt"""
        try:
            cursor = self.collection.find({"prompt_id": prompt_id}).sort("timestamp", -1)
            sessions = []
            
            async for session_dict in cursor:
                sessions.append(Session(**session_dict))
            
            logger.info("Sessions retrieved for prompt", prompt_id=prompt_id, count=len(sessions))
            
            return sessions
            
        except Exception as e:
            logger.error("Failed to get sessions by prompt", error=str(e), prompt_id=prompt_id)
            raise
    
    async def get_sessions_by_stage(self, prompt_id: str, stage: SessionStage) -> List[Session]:
        """Obtém sessões de um prompt por estágio"""
        try:
            cursor = self.collection.find({
                "prompt_id": prompt_id,
                "stage": stage
            }).sort("timestamp", -1)
            
            sessions = []
            async for session_dict in cursor:
                sessions.append(Session(**session_dict))
            
            logger.info(
                "Sessions retrieved by stage",
                prompt_id=prompt_id,
                stage=stage,
                count=len(sessions)
            )
            
            return sessions
            
        except Exception as e:
            logger.error("Failed to get sessions by stage", error=str(e), prompt_id=prompt_id, stage=stage)
            raise
    
    async def update_session_status(self, session_id: str, status: SessionStatus) -> bool:
        """Atualiza o status de uma sessão"""
        try:
            if not ObjectId.is_valid(session_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(session_id)},
                {"$set": {"status": status}}
            )
            
            success = result.modified_count > 0
            
            if success:
                logger.info("Session status updated", session_id=session_id, status=status)
            else:
                logger.warning("Session not found for status update", session_id=session_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to update session status", error=str(e), session_id=session_id)
            raise
    
    async def add_session_log(self, session_id: str, message: str) -> bool:
        """Adiciona uma mensagem ao log da sessão"""
        try:
            if not ObjectId.is_valid(session_id):
                return False
            
            timestamp = datetime.utcnow()
            log_entry = f"[{timestamp.strftime('%H:%M:%S')}] {message}"
            
            result = await self.collection.update_one(
                {"_id": ObjectId(session_id)},
                {"$push": {"log": log_entry}}
            )
            
            success = result.modified_count > 0
            
            if success:
                logger.debug("Session log added", session_id=session_id, message=message)
            else:
                logger.warning("Session not found for log update", session_id=session_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to add session log", error=str(e), session_id=session_id)
            raise
    
    async def update_session(self, session_id: str, update_data: SessionUpdate) -> bool:
        """Atualiza uma sessão"""
        try:
            if not ObjectId.is_valid(session_id):
                return False
            
            # Build update dict
            update_dict = {}
            if update_data.status is not None:
                update_dict["status"] = update_data.status
            if update_data.log is not None:
                update_dict["log"] = update_data.log
            
            if not update_dict:
                return True  # Nothing to update
            
            result = await self.collection.update_one(
                {"_id": ObjectId(session_id)},
                {"$set": update_dict}
            )
            
            success = result.modified_count > 0
            
            if success:
                logger.info("Session updated", session_id=session_id)
            else:
                logger.warning("Session not found for update", session_id=session_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to update session", error=str(e), session_id=session_id)
            raise
    
    async def delete_session(self, session_id: str) -> bool:
        """Deleta uma sessão"""
        try:
            if not ObjectId.is_valid(session_id):
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(session_id)})
            
            success = result.deleted_count > 0
            
            if success:
                logger.info("Session deleted", session_id=session_id)
            else:
                logger.warning("Session not found for deletion", session_id=session_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to delete session", error=str(e), session_id=session_id)
            raise
    
    async def get_session_stats(self, prompt_id: str) -> dict:
        """Obtém estatísticas das sessões de um prompt"""
        try:
            pipeline = [
                {"$match": {"prompt_id": prompt_id}},
                {
                    "$group": {
                        "_id": "$status",
                        "count": {"$sum": 1}
                    }
                }
            ]
            
            cursor = self.collection.aggregate(pipeline)
            stats = {}
            
            async for doc in cursor:
                stats[doc["_id"]] = doc["count"]
            
            # Get total count
            total = await self.collection.count_documents({"prompt_id": prompt_id})
            stats["total"] = total
            
            logger.info("Session stats retrieved", prompt_id=prompt_id, stats=stats)
            
            return stats
            
        except Exception as e:
            logger.error("Failed to get session stats", error=str(e), prompt_id=prompt_id)
            raise
