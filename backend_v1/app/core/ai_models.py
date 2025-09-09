"""
Global AI Models Manager
Manages the initialization and caching of AI models for the validation executor
"""
import asyncio
import structlog
from typing import Dict, Any, Optional
import torch
import clip
from transformers import BlipProcessor, BlipForConditionalGeneration
import google.generativeai as genai
from app.core.config import settings

logger = structlog.get_logger(__name__)

# Global model cache
_global_models = {
    "clip_model": None,
    "clip_preprocess": None,
    "blip_processor": None,
    "blip_model": None,
    "gemini_model": None,
    "models_initialized": False,
    "initialization_lock": asyncio.Lock()
}

async def initialize_ai_models() -> bool:
    """
    Initialize AI models globally (thread-safe)
    Returns True if models were initialized successfully
    """
    global _global_models
    
    # Check if models are already initialized
    if _global_models["models_initialized"]:
        logger.info("AI models already initialized, reusing global models")
        return True
    
    # Use lock to prevent concurrent initialization
    async with _global_models["initialization_lock"]:
        # Double-check after acquiring lock
        if _global_models["models_initialized"]:
            logger.info("AI models already initialized by another process")
            return True
        
        logger.info("Initializing AI models globally")
        
        try:
            # Initialize CLIP (Tier 1 - Local)
            try:
                _global_models["clip_model"], _global_models["clip_preprocess"] = clip.load("ViT-B/32", device="cpu")
                logger.info("CLIP model loaded successfully")
            except Exception as e:
                logger.error("Failed to load CLIP model", error=str(e))
                return False
            
            # Initialize BLIP (Tier 1 - Optional)
            if settings.ENABLE_BLIP_CAPTION:
                try:
                    _global_models["blip_processor"] = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
                    _global_models["blip_model"] = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
                    logger.info("BLIP model loaded successfully")
                except Exception as e:
                    logger.warning("Failed to load BLIP model", error=str(e))
            
            # Initialize Gemini (Tier 2 - Fallback)
            if settings.ENABLE_GEMINI_FALLBACK and settings.GEMINI_API_KEY:
                try:
                    genai.configure(api_key=settings.GEMINI_API_KEY)
                    _global_models["gemini_model"] = genai.GenerativeModel('gemini-pro-vision')
                    logger.info("Gemini model configured successfully")
                except Exception as e:
                    logger.warning("Failed to configure Gemini model", error=str(e))
            
            # Mark models as initialized
            _global_models["models_initialized"] = True
            logger.info("AI models initialized globally and ready for reuse")
            return True
            
        except Exception as e:
            logger.error("Failed to initialize AI models", error=str(e))
            return False

def get_global_models() -> Dict[str, Any]:
    """
    Get the global models dictionary
    Returns the models dictionary (read-only access)
    """
    return _global_models

def is_models_initialized() -> bool:
    """
    Check if models are initialized
    Returns True if models are ready to use
    """
    return _global_models["models_initialized"]

def get_clip_model():
    """Get CLIP model"""
    return _global_models["clip_model"]

def get_clip_preprocess():
    """Get CLIP preprocess function"""
    return _global_models["clip_preprocess"]

def get_blip_processor():
    """Get BLIP processor"""
    return _global_models["blip_processor"]

def get_blip_model():
    """Get BLIP model"""
    return _global_models["blip_model"]

def get_gemini_model():
    """Get Gemini model"""
    return _global_models["gemini_model"]

async def cleanup_models():
    """
    Cleanup models and free memory
    This should be called when the worker is shutting down
    """
    global _global_models
    
    if not _global_models["models_initialized"]:
        return
    
    logger.info("Cleaning up AI models")
    
    try:
        # Clear models
        _global_models["clip_model"] = None
        _global_models["clip_preprocess"] = None
        _global_models["blip_processor"] = None
        _global_models["blip_model"] = None
        _global_models["gemini_model"] = None
        _global_models["models_initialized"] = False
        
        # Clear CUDA cache if available
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        logger.info("AI models cleaned up successfully")
        
    except Exception as e:
        logger.error("Error cleaning up AI models", error=str(e))
