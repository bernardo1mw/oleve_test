import structlog
import logging
import sys
from typing import Any, Dict
from app.core.config import settings

def setup_logging():
    """Setup structured logging with correlation ID support"""
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.LOG_FORMAT == "json" else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL.upper()),
    )

def get_logger(name: str = None) -> structlog.BoundLogger:
    """Get a logger with correlation ID support"""
    return structlog.get_logger(name)

def log_with_correlation_id(logger: structlog.BoundLogger, correlation_id: str, **kwargs) -> structlog.BoundLogger:
    """Add correlation ID to logger context"""
    return logger.bind(correlation_id=correlation_id, **kwargs)

class CorrelationIdMiddleware:
    """Middleware to add correlation ID to request context"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        import uuid
        
        # Generate correlation ID
        correlation_id = str(uuid.uuid4())
        
        # Add to scope
        scope["correlation_id"] = correlation_id
        
        # Create logger with correlation ID
        logger = get_logger("http").bind(correlation_id=correlation_id)
        
        # Add to scope for access in views
        scope["logger"] = logger
        
        await self.app(scope, receive, send)

# Custom processor for correlation ID
def add_correlation_id(logger, method_name, event_dict):
    """Add correlation ID to log entries if available"""
    import asyncio
    
    try:
        # Try to get correlation ID from current task context
        task = asyncio.current_task()
        if task and hasattr(task, 'context'):
            correlation_id = getattr(task.context, 'correlation_id', None)
            if correlation_id:
                event_dict['correlation_id'] = correlation_id
    except RuntimeError:
        # No event loop or task context
        pass
    
    return event_dict
