from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
import structlog

from app.core.logging import get_logger

logger = get_logger(__name__)

class DatabaseMigrations:
    """Gerenciador de migrações do MongoDB"""
    
    def __init__(self):
        self.client = AsyncIOMotorClient(settings.MONGODB_URI)
        self.database = self.client[settings.MONGODB_DATABASE]
    
    async def run_migrations(self):
        """Executa todas as migrações"""
        logger.info("Starting database migrations")
        
        try:
            # Create collections if they don't exist
            await self._create_collections()
            
            # Create indexes
            await self._create_indexes()
            
            # Create unique constraints
            await self._create_unique_constraints()
            
            logger.info("Database migrations completed successfully")
            
        except Exception as e:
            logger.error("Database migration failed", error=str(e))
            raise
    
    async def _create_collections(self):
        """Cria as coleções se não existirem"""
        collections = ["prompts", "sessions", "pins"]
        
        for collection_name in collections:
            try:
                # Check if collection exists
                collections_list = await self.database.list_collection_names()
                
                if collection_name not in collections_list:
                    await self.database.create_collection(collection_name)
                    logger.info(f"Created collection: {collection_name}")
                else:
                    logger.info(f"Collection already exists: {collection_name}")
                    
            except Exception as e:
                logger.error(f"Failed to create collection {collection_name}", error=str(e))
                raise
    
    async def _create_indexes(self):
        """Cria índices otimizados para performance"""
        
        # Prompts collection indexes
        prompts_collection = self.database.prompts
        
        # Index for status queries
        await prompts_collection.create_index("status")
        logger.info("Created index: prompts.status")
        
        # Index for created_at queries (for sorting)
        await prompts_collection.create_index("created_at")
        logger.info("Created index: prompts.created_at")
        
        # Compound index for status + created_at
        await prompts_collection.create_index([("status", 1), ("created_at", -1)])
        logger.info("Created compound index: prompts.status_created_at")
        
        # Sessions collection indexes
        sessions_collection = self.database.sessions
        
        # Index for prompt_id queries
        await sessions_collection.create_index("prompt_id")
        logger.info("Created index: sessions.prompt_id")
        
        # Index for stage queries
        await sessions_collection.create_index("stage")
        logger.info("Created index: sessions.stage")
        
        # Index for timestamp queries
        await sessions_collection.create_index("timestamp")
        logger.info("Created index: sessions.timestamp")
        
        # Compound index for prompt_id + stage
        await sessions_collection.create_index([("prompt_id", 1), ("stage", 1)])
        logger.info("Created compound index: sessions.prompt_id_stage")
        
        # Compound index for prompt_id + timestamp
        await sessions_collection.create_index([("prompt_id", 1), ("timestamp", -1)])
        logger.info("Created compound index: sessions.prompt_id_timestamp")
        
        # Pins collection indexes
        pins_collection = self.database.pins
        
        # Index for prompt_id queries
        await pins_collection.create_index("prompt_id")
        logger.info("Created index: pins.prompt_id")
        
        # Index for status queries
        await pins_collection.create_index("status")
        logger.info("Created index: pins.status")
        
        # Index for match_score queries
        await pins_collection.create_index("match_score")
        logger.info("Created index: pins.match_score")
        
        # Index for pin_url queries
        await pins_collection.create_index("pin_url")
        logger.info("Created index: pins.pin_url")
        
        # Compound index for prompt_id + status
        await pins_collection.create_index([("prompt_id", 1), ("status", 1)])
        logger.info("Created compound index: pins.prompt_id_status")
        
        # Compound index for prompt_id + match_score
        await pins_collection.create_index([("prompt_id", 1), ("match_score", -1)])
        logger.info("Created compound index: pins.prompt_id_match_score")
        
        # Compound index for prompt_id + status + match_score
        await pins_collection.create_index([
            ("prompt_id", 1),
            ("status", 1),
            ("match_score", -1)
        ])
        logger.info("Created compound index: pins.prompt_id_status_match_score")
    
    async def _create_unique_constraints(self):
        """Cria constraints únicos"""
        
        # Unique constraint for prompt_id + pin_url in pins collection
        pins_collection = self.database.pins
        
        try:
            await pins_collection.create_index(
                [("prompt_id", 1), ("pin_url", 1)],
                unique=True,
                name="unique_prompt_pin_url"
            )
            logger.info("Created unique constraint: pins.prompt_id_pin_url")
        except Exception as e:
            # Index might already exist
            logger.info("Unique constraint already exists or failed to create: pins.prompt_id_pin_url")
    
    async def get_index_info(self):
        """Obtém informações sobre os índices existentes"""
        collections = ["prompts", "sessions", "pins"]
        index_info = {}
        
        for collection_name in collections:
            try:
                collection = self.database[collection_name]
                indexes = await collection.index_information()
                index_info[collection_name] = indexes
                
                logger.info(f"Indexes for {collection_name}: {list(indexes.keys())}")
                
            except Exception as e:
                logger.error(f"Failed to get index info for {collection_name}", error=str(e))
        
        return index_info
    
    async def drop_all_indexes(self):
        """Remove todos os índices (apenas para desenvolvimento)"""
        if settings.ENVIRONMENT != "development":
            logger.warning("Cannot drop indexes in non-development environment")
            return
        
        collections = ["prompts", "sessions", "pins"]
        
        for collection_name in collections:
            try:
                collection = self.database[collection_name]
                await collection.drop_indexes()
                logger.info(f"Dropped all indexes for {collection_name}")
                
            except Exception as e:
                logger.error(f"Failed to drop indexes for {collection_name}", error=str(e))
    
    async def close(self):
        """Fecha a conexão com o banco"""
        self.client.close()

# Global migration instance
migrations = DatabaseMigrations()

async def run_database_migrations():
    """Função para executar migrações"""
    await migrations.run_migrations()

async def get_database_index_info():
    """Função para obter informações dos índices"""
    return await migrations.get_index_info()
