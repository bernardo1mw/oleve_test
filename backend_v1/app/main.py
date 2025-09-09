from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog
import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import REGISTRY

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.database_migrations import run_database_migrations
from app.core.middleware import (
    rate_limit_middleware,
    validation_middleware,
    error_handling_middleware,
    logging_middleware
)
from app.api.v1.api import api_router

# Setup logging
setup_logging()
logger = structlog.get_logger()

# Prometheus metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency')

# Create FastAPI app
app = FastAPI(
    title="Oleve AI System",
    description="AI-powered Pinterest image validation system",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.middleware("http")(logging_middleware)
app.middleware("http")(error_handling_middleware)
app.middleware("http")(validation_middleware)
app.middleware("http")(rate_limit_middleware)

# Include API routes
app.include_router(api_router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    """Evento executado na inicialização da aplicação"""
    logger.info("Starting Oleve AI System")
    
    try:
        # Connect to MongoDB
        await connect_to_mongo()
        logger.info("Connected to MongoDB")
        
        # Run database migrations
        await run_database_migrations()
        logger.info("Database migrations completed")
        
        logger.info("Application startup completed successfully")
        
    except Exception as e:
        logger.error("Application startup failed", error=str(e))
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Evento executado no encerramento da aplicação"""
    logger.info("Shutting down Oleve AI System")
    
    try:
        # Close MongoDB connection
        await close_mongo_connection()
        logger.info("MongoDB connection closed")
        
        logger.info("Application shutdown completed")
        
    except Exception as e:
        logger.error("Application shutdown error", error=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return JSONResponse(
        content=generate_latest(REGISTRY),
        media_type=CONTENT_TYPE_LATEST
    )

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Oleve AI System API",
        "version": "1.0.0",
        "docs": "/docs" if settings.ENVIRONMENT != "production" else None
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
