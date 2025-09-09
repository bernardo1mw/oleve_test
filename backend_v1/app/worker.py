import asyncio
import structlog
from celery import Celery
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.database import connect_to_mongo
from app.core.ai_models import initialize_ai_models

# Setup logging
setup_logging()
logger = structlog.get_logger(__name__)

# Create Celery app
celery_app = Celery(
    "oleve_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.worker"]
)

# Global event loop for MongoDB connection
_global_loop = None
_mongo_connected = False

def ensure_mongo_connection():
    """Ensure MongoDB connection is established globally"""
    global _global_loop, _mongo_connected
    
    if not _mongo_connected:
        try:
            # Create global event loop if it doesn't exist
            if _global_loop is None or _global_loop.is_closed():
                _global_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(_global_loop)
            
            # Connect to MongoDB
            _global_loop.run_until_complete(connect_to_mongo())
            _mongo_connected = True
            logger.info("MongoDB connection established globally")
            
        except Exception as e:
            logger.error("Failed to establish MongoDB connection", error=str(e))
            raise

def ensure_ai_models():
    """Ensure AI models are initialized globally"""
    global _global_loop
    
    try:
        # Create global event loop if it doesn't exist
        if _global_loop is None or _global_loop.is_closed():
            _global_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(_global_loop)
        
        # Initialize AI models
        success = _global_loop.run_until_complete(initialize_ai_models())
        
        if success:
            logger.info("AI models initialized globally")
        else:
            logger.error("Failed to initialize AI models")
            raise Exception("Failed to initialize AI models")
            
    except Exception as e:
        logger.error("Failed to initialize AI models", error=str(e))
        raise

def get_global_loop():
    """Get the global event loop"""
    global _global_loop
    if _global_loop is None or _global_loop.is_closed():
        _global_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_global_loop)
    return _global_loop

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    broker_connection_retry_on_startup=True,
)

# Register worker initialization
celery_app.on_after_configure.connect(lambda sender, **kwargs: ensure_mongo_connection())
celery_app.on_after_configure.connect(lambda sender, **kwargs: ensure_ai_models())

@celery_app.task(bind=True, name="run_agent_pipeline")
def run_agent_pipeline(self, prompt_id: str):
    """Tarefa Celery para executar o pipeline completo do agente"""
    try:
        logger.info("Starting agent pipeline task", prompt_id=prompt_id, task_id=self.request.id)
        
        # Import here to avoid circular imports
        from app.services.agent_orchestrator import AgentOrchestrator
        
        # Ensure MongoDB connection is established globally
        ensure_mongo_connection()
        
        # Use global event loop
        loop = get_global_loop()
        
        try:
            # Create orchestrator and run pipeline
            orchestrator = AgentOrchestrator()
            correlation_id = loop.run_until_complete(orchestrator.start_pipeline(prompt_id))
            
            logger.info(
                "Agent pipeline completed successfully",
                prompt_id=prompt_id,
                task_id=self.request.id,
                correlation_id=correlation_id
            )
            
            return {
                "status": "success",
                "prompt_id": prompt_id,
                "correlation_id": correlation_id,
                "task_id": self.request.id
            }
            
        finally:
            # Don't close the global loop
            pass
            
    except Exception as e:
        logger.error(
            "Agent pipeline task failed",
            prompt_id=prompt_id,
            task_id=self.request.id,
            error=str(e)
        )
        
        # Update task state
        self.update_state(
            state="FAILURE",
            meta={
                "error": str(e),
                "prompt_id": prompt_id,
                "task_id": self.request.id
            }
        )
        
        raise

@celery_app.task(bind=True, name="run_warmup_stage")
def run_warmup_stage(self, prompt_id: str, prompt_text: str, warmup_mode: str):
    """Tarefa Celery para executar apenas o estágio de warm-up"""
    try:
        logger.info("Starting warmup stage task", prompt_id=prompt_id, task_id=self.request.id)
        
        # Import here to avoid circular imports
        from app.services.agent_orchestrator import AgentOrchestrator
        
        # Ensure MongoDB connection is established globally
        ensure_mongo_connection()
        
        # Use global event loop
        loop = get_global_loop()
        
        try:
            # Create orchestrator and run warmup only
            orchestrator = AgentOrchestrator()
            
            # Initialize context
            context = {
                "prompt_id": prompt_id,
                "prompt_text": prompt_text,
                "warmup_mode": warmup_mode,
                "correlation_id": str(self.request.id)
            }
            
            # Run warmup stage
            result = loop.run_until_complete(orchestrator._execute_warmup_stage(context))
            
            logger.info(
                "Warmup stage completed successfully",
                prompt_id=prompt_id,
                task_id=self.request.id
            )
            
            return {
                "status": "success",
                "stage": "warmup",
                "prompt_id": prompt_id,
                "task_id": self.request.id
            }
            
        finally:
            # Don't close the global loop
            pass
            
    except Exception as e:
        logger.error(
            "Warmup stage task failed",
            prompt_id=prompt_id,
            task_id=self.request.id,
            error=str(e)
        )
        
        self.update_state(
            state="FAILURE",
            meta={
                "error": str(e),
                "stage": "warmup",
                "prompt_id": prompt_id,
                "task_id": self.request.id
            }
        )
        
        raise

@celery_app.task(bind=True, name="run_scraping_stage")
def run_scraping_stage(self, prompt_id: str, prompt_text: str, cookies: list = None):
    """Tarefa Celery para executar apenas o estágio de scraping"""
    try:
        logger.info("Starting scraping stage task", prompt_id=prompt_id, task_id=self.request.id)
        
        # Import here to avoid circular imports
        from app.services.agent_orchestrator import AgentOrchestrator
        
        # Ensure MongoDB connection is established globally
        ensure_mongo_connection()
        
        # Use global event loop
        loop = get_global_loop()
        
        try:
            # Create orchestrator and run scraping only
            orchestrator = AgentOrchestrator()
            
            # Initialize context
            context = {
                "prompt_id": prompt_id,
                "prompt_text": prompt_text,
                "pinterest_cookies": cookies or [],
                "correlation_id": str(self.request.id)
            }
            
            # Run scraping stage
            result = loop.run_until_complete(orchestrator._execute_scraping_stage(context))
            
            logger.info(
                "Scraping stage completed successfully",
                prompt_id=prompt_id,
                task_id=self.request.id,
                pin_count=result.get("pin_count", 0)
            )
            
            return {
                "status": "success",
                "stage": "scraping",
                "prompt_id": prompt_id,
                "pin_count": result.get("pin_count", 0),
                "task_id": self.request.id
            }
            
        finally:
            # Don't close the global loop
            pass
            
    except Exception as e:
        logger.error(
            "Scraping stage task failed",
            prompt_id=prompt_id,
            task_id=self.request.id,
            error=str(e)
        )
        
        self.update_state(
            state="FAILURE",
            meta={
                "error": str(e),
                "stage": "scraping",
                "prompt_id": prompt_id,
                "task_id": self.request.id
            }
        )
        
        raise

@celery_app.task(bind=True, name="run_validation_stage")
def run_validation_stage(self, prompt_id: str, scraped_pins: list):
    """Tarefa Celery para executar apenas o estágio de validação"""
    try:
        logger.info("Starting validation stage task", prompt_id=prompt_id, task_id=self.request.id)
        
        # Import here to avoid circular imports
        from app.services.agent_orchestrator import AgentOrchestrator
        
        # Ensure MongoDB connection is established globally
        ensure_mongo_connection()
        
        # Use global event loop
        loop = get_global_loop()
        
        try:
            # Create orchestrator and run validation only
            orchestrator = AgentOrchestrator()
            
            # Initialize context
            context = {
                "prompt_id": prompt_id,
                "scraped_pins": scraped_pins,
                "correlation_id": str(self.request.id)
            }
            
            # Run validation stage
            result = loop.run_until_complete(orchestrator._execute_validation_stage(context))
            
            validated_pins = result.get("validated_pins", [])
            approved_count = len([p for p in validated_pins if p.get("status") == "approved"])
            
            logger.info(
                "Validation stage completed successfully",
                prompt_id=prompt_id,
                task_id=self.request.id,
                total_pins=len(validated_pins),
                approved_count=approved_count
            )
            
            return {
                "status": "success",
                "stage": "validation",
                "prompt_id": prompt_id,
                "total_pins": len(validated_pins),
                "approved_count": approved_count,
                "task_id": self.request.id
            }
            
        finally:
            # Don't close the global loop
            pass
            
    except Exception as e:
        logger.error(
            "Validation stage task failed",
            prompt_id=prompt_id,
            task_id=self.request.id,
            error=str(e)
        )
        
        self.update_state(
            state="FAILURE",
            meta={
                "error": str(e),
                "stage": "validation",
                "prompt_id": prompt_id,
                "task_id": self.request.id
            }
        )
        
        raise

@celery_app.task(bind=True, name="run_orchestrated_pipeline")
def run_orchestrated_pipeline(self, prompt_id: str, prompt_text: str, warmup_mode: str = "full"):
    """Tarefa Celery orquestradora que coordena todos os estágios sequencialmente"""
    try:
        logger.info("Starting orchestrated pipeline", prompt_id=prompt_id, task_id=self.request.id)
        
        # Import here to avoid circular imports
        from app.services.agent_orchestrator import AgentOrchestrator
        
        # Ensure MongoDB connection is established globally
        ensure_mongo_connection()
        
        # Use global event loop
        loop = get_global_loop()
        
        try:
            # Create orchestrator and run complete pipeline
            orchestrator = AgentOrchestrator()
            correlation_id = loop.run_until_complete(
                orchestrator.start_orchestrated_pipeline(
                    prompt_id=prompt_id,
                    prompt_text=prompt_text,
                    warmup_mode=warmup_mode,
                    task_id=self.request.id
                )
            )
            
            logger.info(
                "Orchestrated pipeline completed successfully",
                prompt_id=prompt_id,
                task_id=self.request.id,
                correlation_id=correlation_id
            )
            
            return {
                "status": "success",
                "prompt_id": prompt_id,
                "correlation_id": correlation_id,
                "task_id": self.request.id,
                "message": "Pipeline completed successfully"
            }
            
        finally:
            # Don't close the global loop
            pass
            
    except Exception as e:
        logger.error(
            "Orchestrated pipeline failed",
            prompt_id=prompt_id,
            task_id=self.request.id,
            error=str(e)
        )
        
        # Update task state
        self.update_state(
            state="FAILURE",
            meta={
                "error": str(e),
                "prompt_id": prompt_id,
                "task_id": self.request.id
            }
        )
        
        raise

@celery_app.task(bind=True, name="cleanup_old_data")
def cleanup_old_data(self, days_old: int = 30):
    """Tarefa Celery para limpeza de dados antigos"""
    try:
        logger.info("Starting cleanup task", days_old=days_old, task_id=self.request.id)
        
        # Ensure MongoDB connection is established globally
        ensure_mongo_connection()
        
        # Use global event loop
        loop = get_global_loop()
        
        try:
            # Import here to avoid circular imports
            from app.core.database import get_prompts_collection, get_sessions_collection, get_pins_collection
            from datetime import datetime, timedelta
            
            # Calculate cutoff date
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            # Clean up old prompts
            prompts_collection = get_prompts_collection()
            prompts_result = loop.run_until_complete(
                prompts_collection.delete_many({"created_at": {"$lt": cutoff_date}})
            )
            
            # Clean up old sessions
            sessions_collection = get_sessions_collection()
            sessions_result = loop.run_until_complete(
                sessions_collection.delete_many({"timestamp": {"$lt": cutoff_date}})
            )
            
            # Clean up old pins
            pins_collection = get_pins_collection()
            pins_result = loop.run_until_complete(
                pins_collection.delete_many({"metadata.collected_at": {"$lt": cutoff_date}})
            )
            
            logger.info(
                "Cleanup completed successfully",
                task_id=self.request.id,
                prompts_deleted=prompts_result.deleted_count,
                sessions_deleted=sessions_result.deleted_count,
                pins_deleted=pins_result.deleted_count
            )
            
            return {
                "status": "success",
                "prompts_deleted": prompts_result.deleted_count,
                "sessions_deleted": sessions_result.deleted_count,
                "pins_deleted": pins_result.deleted_count,
                "task_id": self.request.id
            }
            
        finally:
            # Don't close the global loop
            pass
            
    except Exception as e:
        logger.error(
            "Cleanup task failed",
            task_id=self.request.id,
            error=str(e)
        )
        
        self.update_state(
            state="FAILURE",
            meta={
                "error": str(e),
                "task_id": self.request.id
            }
        )
        
        raise

if __name__ == "__main__":
    celery_app.start()
