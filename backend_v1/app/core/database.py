import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

class Database:
    client: AsyncIOMotorClient = None
    database = None

db = Database()

async def connect_to_mongo():
    """Conectar ao MongoDB com retry para Replica Set"""
    max_retries = 10
    retry_delay = 3
    
    for attempt in range(max_retries):
        try:
            logger.info("Connecting to MongoDB", uri=settings.MONGODB_URI, attempt=attempt + 1)
            
            db.client = AsyncIOMotorClient(settings.MONGODB_URI)
            db.database = db.client[settings.MONGODB_DATABASE]
            
            # Test connection
            await db.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            return
            
        except Exception as e:
            logger.warning(
                "Failed to connect to MongoDB", 
                error=str(e), 
                attempt=attempt + 1, 
                max_retries=max_retries
            )
            
            if attempt < max_retries - 1:
                logger.info(f"Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 1.5, 10)  # Exponential backoff
            else:
                logger.error("Failed to connect to MongoDB after all retries")
                raise

async def close_mongo_connection():
    """Fechar conexão com MongoDB"""
    try:
        if db.client:
            db.client.close()
            logger.info("MongoDB connection closed")
    except Exception as e:
        logger.error("Error closing MongoDB connection", error=str(e))

def get_collection(collection_name: str):
    """Obter coleção do MongoDB"""
    return db.database[collection_name]

# Collections
def get_prompts_collection():
    return get_collection("prompts")

def get_sessions_collection():
    return get_collection("sessions")

def get_pins_collection():
    return get_collection("pins")
