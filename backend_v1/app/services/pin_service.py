from typing import List, Optional, Dict, Any
from datetime import datetime
from bson import ObjectId
import structlog

from app.core.database import get_pins_collection
from app.models.pin import Pin, PinCreate, PinUpdate, PinStatus
from app.core.logging import get_logger

logger = get_logger(__name__)

class PinService:
    """Serviço para gerenciamento de pins"""
    
    def __init__(self):
        self.collection = get_pins_collection()
    
    async def create_pin(self, pin_data: PinCreate) -> Pin:
        """Cria um novo pin"""
        try:
            pin_dict = {
                "prompt_id": pin_data.prompt_id,
                "image_url": pin_data.image_url,
                "pin_url": pin_data.pin_url,
                "title": pin_data.title,
                "description": pin_data.description,
                "match_score": pin_data.match_score,
                "status": pin_data.status,
                "ai_explanation": pin_data.ai_explanation,
                "metadata": {
                    **pin_data.metadata,
                    "collected_at": datetime.utcnow()
                }
            }
            
            result = await self.collection.insert_one(pin_dict)
            pin_dict["_id"] = str(result.inserted_id)
            
            logger.info(
                "Pin created",
                pin_id=str(result.inserted_id),
                prompt_id=pin_data.prompt_id,
                status=pin_data.status,
                score=pin_data.match_score
            )
            
            return Pin(**pin_dict)
            
        except Exception as e:
            logger.error("Failed to create pin", error=str(e))
            raise
    
    async def get_pin(self, pin_id: str) -> Optional[Pin]:
        """Obtém um pin por ID"""
        try:
            if not ObjectId.is_valid(pin_id):
                return None
            
            pin_dict = await self.collection.find_one({"_id": ObjectId(pin_id)})
            
            if not pin_dict:
                return None
            
            # Convert ObjectId to string for Pydantic
            pin_dict["_id"] = str(pin_dict["_id"])
            
            return Pin(**pin_dict)
            
        except Exception as e:
            logger.error("Failed to get pin", error=str(e), pin_id=pin_id)
            raise
    
    async def get_pins_by_prompt(
        self,
        prompt_id: str,
        status: Optional[str] = None,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
        skip: int = 0,
        limit: int = 20,
        sort_by: str = "match_score",
        sort_order: str = "desc"
    ) -> List[Pin]:
        """Obtém pins de um prompt com filtros e paginação"""
        try:
            # Build filter
            filter_dict = {"prompt_id": prompt_id}
            if status:
                filter_dict["status"] = status
            if min_score is not None:
                filter_dict["match_score"] = {"$gte": min_score}
            if max_score is not None:
                if "match_score" in filter_dict:
                    filter_dict["match_score"]["$lte"] = max_score
                else:
                    filter_dict["match_score"] = {"$lte": max_score}
            
            # Build sort
            sort_direction = -1 if sort_order == "desc" else 1
            sort_dict = {sort_by: sort_direction}
            
            # Execute query
            cursor = self.collection.find(filter_dict).sort(sort_dict).skip(skip).limit(limit)
            pins = []
            
            async for pin_dict in cursor:
                # Convert ObjectId to string for Pydantic
                pin_dict["_id"] = str(pin_dict["_id"])
                pins.append(Pin(**pin_dict))
            
            logger.info(
                "Pins retrieved",
                prompt_id=prompt_id,
                count=len(pins),
                skip=skip,
                limit=limit,
                status=status
            )
            
            return pins
            
        except Exception as e:
            logger.error("Failed to get pins by prompt", error=str(e), prompt_id=prompt_id)
            raise
    
    async def get_approved_pins(self, prompt_id: str, skip: int = 0, limit: int = 20) -> List[Pin]:
        """Obtém apenas pins aprovados de um prompt"""
        return await self.get_pins_by_prompt(
            prompt_id=prompt_id,
            status="approved",
            skip=skip,
            limit=limit
        )
    
    async def get_disqualified_pins(self, prompt_id: str, skip: int = 0, limit: int = 20) -> List[Pin]:
        """Obtém apenas pins desqualificados de um prompt"""
        return await self.get_pins_by_prompt(
            prompt_id=prompt_id,
            status="disqualified",
            skip=skip,
            limit=limit
        )
    
    async def update_pin(self, pin_id: str, update_data: PinUpdate) -> bool:
        """Atualiza um pin"""
        try:
            if not ObjectId.is_valid(pin_id):
                return False
            
            # Build update dict
            update_dict = {}
            if update_data.match_score is not None:
                update_dict["match_score"] = update_data.match_score
            if update_data.status is not None:
                update_dict["status"] = update_data.status
            if update_data.ai_explanation is not None:
                update_dict["ai_explanation"] = update_data.ai_explanation
            if update_data.metadata is not None:
                update_dict["metadata"] = update_data.metadata
            
            if not update_dict:
                return True  # Nothing to update
            
            result = await self.collection.update_one(
                {"_id": ObjectId(pin_id)},
                {"$set": update_dict}
            )
            
            success = result.modified_count > 0
            
            if success:
                logger.info("Pin updated", pin_id=pin_id)
            else:
                logger.warning("Pin not found for update", pin_id=pin_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to update pin", error=str(e), pin_id=pin_id)
            raise
    
    async def delete_pin(self, pin_id: str) -> bool:
        """Deleta um pin"""
        try:
            if not ObjectId.is_valid(pin_id):
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(pin_id)})
            
            success = result.deleted_count > 0
            
            if success:
                logger.info("Pin deleted", pin_id=pin_id)
            else:
                logger.warning("Pin not found for deletion", pin_id=pin_id)
            
            return success
            
        except Exception as e:
            logger.error("Failed to delete pin", error=str(e), pin_id=pin_id)
            raise
    
    async def get_pin_stats(self, prompt_id: str) -> Dict[str, Any]:
        """Obtém estatísticas dos pins de um prompt"""
        try:
            pipeline = [
                {"$match": {"prompt_id": prompt_id}},
                {
                    "$group": {
                        "_id": None,
                        "total_pins": {"$sum": 1},
                        "approved_pins": {
                            "$sum": {"$cond": [{"$eq": ["$status", "approved"]}, 1, 0]}
                        },
                        "disqualified_pins": {
                            "$sum": {"$cond": [{"$eq": ["$status", "disqualified"]}, 1, 0]}
                        },
                        "average_score": {"$avg": "$match_score"},
                        "min_score": {"$min": "$match_score"},
                        "max_score": {"$max": "$match_score"}
                    }
                }
            ]
            
            cursor = self.collection.aggregate(pipeline)
            stats = {}
            
            async for doc in cursor:
                stats = {
                    "total_pins": doc["total_pins"],
                    "approved_pins": doc["approved_pins"],
                    "disqualified_pins": doc["disqualified_pins"],
                    "average_score": round(doc["average_score"], 3) if doc["average_score"] else 0.0,
                    "min_score": doc["min_score"] if doc["min_score"] else 0.0,
                    "max_score": doc["max_score"] if doc["max_score"] else 0.0
                }
            
            # Get score distribution
            score_pipeline = [
                {"$match": {"prompt_id": prompt_id}},
                {
                    "$bucket": {
                        "groupBy": "$match_score",
                        "boundaries": [0, 0.2, 0.4, 0.6, 0.8, 1.0],
                        "default": "other",
                        "output": {"count": {"$sum": 1}}
                    }
                }
            ]
            
            score_cursor = self.collection.aggregate(score_pipeline)
            score_distribution = {}
            
            async for doc in score_cursor:
                if doc["_id"] == "other":
                    score_distribution["other"] = doc["count"]
                else:
                    score_distribution[f"{doc['_id']:.1f}"] = doc["count"]
            
            stats["score_distribution"] = score_distribution
            
            logger.info("Pin stats retrieved", prompt_id=prompt_id, stats=stats)
            
            return stats
            
        except Exception as e:
            logger.error("Failed to get pin stats", error=str(e), prompt_id=prompt_id)
            raise
    
    async def get_duplicate_pins(self, prompt_id: str) -> List[Pin]:
        """Obtém pins duplicados baseado na URL"""
        try:
            pipeline = [
                {"$match": {"prompt_id": prompt_id}},
                {
                    "$group": {
                        "_id": "$pin_url",
                        "count": {"$sum": 1},
                        "pins": {"$push": "$$ROOT"}
                    }
                },
                {"$match": {"count": {"$gt": 1}}}
            ]
            
            cursor = self.collection.aggregate(pipeline)
            duplicate_pins = []
            
            async for doc in cursor:
                for pin_dict in doc["pins"]:
                    # Convert ObjectId to string for Pydantic
                    pin_dict["_id"] = str(pin_dict["_id"])
                    duplicate_pins.append(Pin(**pin_dict))
            
            logger.info("Duplicate pins found", prompt_id=prompt_id, count=len(duplicate_pins))
            
            return duplicate_pins
            
        except Exception as e:
            logger.error("Failed to get duplicate pins", error=str(e), prompt_id=prompt_id)
            raise
