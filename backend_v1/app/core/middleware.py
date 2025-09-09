from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
import time
import structlog
from typing import Dict, Tuple
from collections import defaultdict
import asyncio

from app.core.logging import get_logger

logger = get_logger(__name__)

class RateLimiter:
    """Rate limiter simples baseado em token bucket"""
    
    def __init__(self, requests_per_minute: int = 60, requests_per_hour: int = 1000):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.minute_requests: Dict[str, list] = defaultdict(list)
        self.hour_requests: Dict[str, list] = defaultdict(list)
    
    def _get_client_id(self, request: Request) -> str:
        """Obtém identificador único do cliente"""
        # Use X-Forwarded-For if available (behind proxy)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        # Fallback to client host
        return request.client.host if request.client else "unknown"
    
    def is_allowed(self, request: Request) -> Tuple[bool, str]:
        """Verifica se a requisição é permitida"""
        client_id = self._get_client_id(request)
        current_time = time.time()
        
        # Clean old requests
        self._cleanup_old_requests(client_id, current_time)
        
        # Check minute limit
        if len(self.minute_requests[client_id]) >= self.requests_per_minute:
            return False, "Rate limit exceeded: too many requests per minute"
        
        # Check hour limit
        if len(self.hour_requests[client_id]) >= self.requests_per_hour:
            return False, "Rate limit exceeded: too many requests per hour"
        
        # Add current request
        self.minute_requests[client_id].append(current_time)
        self.hour_requests[client_id].append(current_time)
        
        return True, ""
    
    def _cleanup_old_requests(self, client_id: str, current_time: float):
        """Remove requisições antigas"""
        # Remove requests older than 1 minute
        self.minute_requests[client_id] = [
            req_time for req_time in self.minute_requests[client_id]
            if current_time - req_time < 60
        ]
        
        # Remove requests older than 1 hour
        self.hour_requests[client_id] = [
            req_time for req_time in self.hour_requests[client_id]
            if current_time - req_time < 3600
        ]

# Global rate limiter instance
rate_limiter = RateLimiter()

async def rate_limit_middleware(request: Request, call_next):
    """Middleware para rate limiting"""
    # Skip rate limiting for health check and metrics
    if request.url.path in ["/health", "/metrics"]:
        return await call_next(request)
    
    # Check rate limit
    allowed, message = rate_limiter.is_allowed(request)
    
    if not allowed:
        logger.warning(
            "Rate limit exceeded",
            client_ip=request.client.host if request.client else None,
            path=request.url.path
        )
        
        return JSONResponse(
            status_code=429,
            content={
                "error": "Rate limit exceeded",
                "message": message,
                "retry_after": 60
            }
        )
    
    # Add rate limit headers
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(rate_limiter.requests_per_minute)
    response.headers["X-RateLimit-Remaining"] = str(
        rate_limiter.requests_per_minute - len(rate_limiter.minute_requests[rate_limiter._get_client_id(request)])
    )
    
    return response

async def validation_middleware(request: Request, call_next):
    """Middleware para validação básica de requisições"""
    # Validate content type for POST/PUT requests
    if request.method in ["POST", "PUT", "PATCH"]:
        content_type = request.headers.get("content-type", "")
        
        if not content_type.startswith("application/json"):
            logger.warning(
                "Invalid content type",
                method=request.method,
                path=request.url.path,
                content_type=content_type
            )
            
            return JSONResponse(
                status_code=400,
                content={
                    "error": "Invalid content type",
                    "message": "Content-Type must be application/json"
                }
            )
    
    # Validate request size
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > 10 * 1024 * 1024:  # 10MB limit
        logger.warning(
            "Request too large",
            method=request.method,
            path=request.url.path,
            content_length=content_length
        )
        
        return JSONResponse(
            status_code=413,
            content={
                "error": "Request too large",
                "message": "Request body must be less than 10MB"
            }
        )
    
    return await call_next(request)

async def error_handling_middleware(request: Request, call_next):
    """Middleware para tratamento de erros"""
    try:
        response = await call_next(request)
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
        
    except Exception as e:
        # Log unexpected errors
        logger.error(
            "Unexpected error in request",
            method=request.method,
            path=request.url.path,
            error=str(e),
            client_ip=request.client.host if request.client else None
        )
        
        # Return generic error response
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "message": "An unexpected error occurred"
            }
        )

async def logging_middleware(request: Request, call_next):
    """Middleware para logging detalhado"""
    start_time = time.time()
    
    # Log request start
    logger.info(
        "Request started",
        method=request.method,
        path=request.url.path,
        query_params=dict(request.query_params),
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    
    try:
        response = await call_next(request)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Log request completion
        logger.info(
            "Request completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration=duration
        )
        
        # Add duration header
        response.headers["X-Request-Duration"] = str(duration)
        
        return response
        
    except Exception as e:
        # Calculate duration
        duration = time.time() - start_time
        
        # Log request error
        logger.error(
            "Request failed",
            method=request.method,
            path=request.url.path,
            error=str(e),
            duration=duration
        )
        
        raise
