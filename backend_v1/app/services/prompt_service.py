from typing import List, Optional
from datetime import datetime
from bson import ObjectId
import structlog

from app.core.database import get_prompts_collection
from app.models.prompt import Prompt, PromptCreate, PromptUpdate, PromptStatus
from app.core.logging import get_logger

logger = get_logger(__name__)

class PromptService:
    """Serviço para gerenciamento de prompts"""
    
    def __init__(self):
        self.collection = get_prompts_collection()
    
    async def create_prompt(self, prompt_data: PromptCreate) -> Prompt:
        """Cria um novo prompt"""
        try:
            prompt_dict = {
                "text": prompt_data.text,
                "warmup_mode": prompt_data.warmup_mode,
                "status": PromptStatus.PENDING,
                "created_at": datetime.utcnow(),
                "updated_at": None
            }
            
            result = await self.collection.insert_one(prompt_dict)
            prompt_dict["_id"] = str(result.inserted_id)
            
            logger.info("Prompt created", prompt_id=str(result.inserted_id), text=prompt_data.text)
            
            return Prompt(**prompt_dict)
            
        except Exception as e:
            logger.error("Failed to create prompt", error=str(e), text=prompt_data.text)
            raise
    
    async def get_prompt(self, prompt_id: str) -> Optional[Prompt]:
        """Obtém um prompt por ID"""
        try:
            if not ObjectId.is_valid(prompt_id):
                return None
            
            prompt_dict = await self.collection.find_one({"_id": ObjectId(prompt_id)})
            
            if not prompt_dict:
                return None
            
            # Convert ObjectId to string for Pydantic
            prompt_dict["_id"] = str(prompt_dict["_id"])
            
            return Prompt(**prompt_dict)
            
        except Exception as e:
            logger.error("Failed to get prompt", error=str(e), prompt_id=prompt_id)
            raise
    
    async def list_prompts(
        self,
        skip: int = 0,
        limit: int = 10,
        status: Optional[str] = None
    ) -> List[Prompt]:
        """Lista prompts com filtros opcionais"""
        try:
            # Build filter
            filter_dict = {}
            if status:
                filter_dict["status"] = status
            
            # Execute query
            cursor = self.collection.find(filter_dict).sort("created_at", -1).skip(skip).limit(limit)
            prompts = []
            
            async for prompt_dict in cursor:
                # Convert ObjectId to string for Pydantic
                prompt_dict["_id"] = str(prompt_dict["_id"])
                prompts.append(Prompt(**prompt_dict))
            
            logger.info("Prompts listed", count=len(prompts), skip=skip, limit=limit, status=status)
            
            return prompts
            
        except Exception as e:
            logger.error("Failed to list prompts", error=str(e))
            raise
    
    async def update_prompt_status(self, prompt_id: str, status: PromptStatus) -> bool:
        """Atualiza o status de um prompt"""
        try:
            if not ObjectId.is_valid(prompt_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(prompt_id)},
                {
                    "$set": {
                        "status": status,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            success = result.modified_count > 0
            
            if success:
                logger.info("Prompt status updated", prompt_id=prompt_id, status=status)
            else:
                logger.warning("Prompt not found for status update", prompt_id=prompt_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to update prompt status", error=str(e), prompt_id=prompt_id)
            raise
    
    async def update_prompt(self, prompt_id: str, update_data: PromptUpdate) -> bool:
        """Atualiza um prompt"""
        try:
            if not ObjectId.is_valid(prompt_id):
                return False
            
            # Build update dict
            update_dict = {"updated_at": datetime.utcnow()}
            if update_data.status is not None:
                update_dict["status"] = update_data.status
            if update_data.progress is not None:
                update_dict["progress"] = update_data.progress
            
            result = await self.collection.update_one(
                {"_id": ObjectId(prompt_id)},
                {"$set": update_dict}
            )
            
            success = result.modified_count > 0
            
            if success:
                logger.info("Prompt updated", prompt_id=prompt_id, update_data=update_dict)
            else:
                logger.warning("Prompt not found for update", prompt_id=prompt_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to update prompt", error=str(e), prompt_id=prompt_id)
            raise
    
    async def delete_prompt(self, prompt_id: str) -> bool:
        """Deleta um prompt"""
        try:
            if not ObjectId.is_valid(prompt_id):
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(prompt_id)})
            
            success = result.deleted_count > 0
            
            if success:
                logger.info("Prompt deleted", prompt_id=prompt_id)
            else:
                logger.warning("Prompt not found for deletion", prompt_id=prompt_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to delete prompt", error=str(e), prompt_id=prompt_id)
            raise
    
    async def get_prompt_stats(self) -> dict:
        """Obtém estatísticas dos prompts"""
        try:
            pipeline = [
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
            total = await self.collection.count_documents({})
            stats["total"] = total
            
            logger.info("Prompt stats retrieved", stats=stats)
            
            return stats
            
        except Exception as e:
            logger.error("Failed to get prompt stats", error=str(e))
            raise
