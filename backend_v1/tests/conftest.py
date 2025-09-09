import pytest
import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Adiciona o diretório backend ao path
sys.path.append(str(Path(__file__).parent.parent))

@pytest.fixture(scope="session")
def event_loop():
    """Cria event loop para testes assíncronos"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_mongodb():
    """Mock do MongoDB para testes"""
    mock_db = AsyncMock()
    mock_collection = AsyncMock()
    
    # Mock de operações básicas
    mock_collection.find_one.return_value = {"_id": "test_id", "test": True}
    mock_collection.insert_one.return_value = MagicMock(inserted_id="test_id")
    mock_collection.find.return_value = [{"_id": "test_id", "test": True}]
    
    mock_db.__getitem__.return_value = mock_collection
    return mock_db

@pytest.fixture
def mock_redis():
    """Mock do Redis para testes"""
    mock_redis = MagicMock()
    mock_redis.set.return_value = True
    mock_redis.get.return_value = "test_value"
    mock_redis.delete.return_value = 1
    return mock_redis

@pytest.fixture
def sample_prompt_data():
    """Dados de exemplo para prompt"""
    return {
        "text": "boho minimalist bedroom",
        "warmup_mode": "full",
        "status": "pending"
    }

@pytest.fixture
def sample_session_data():
    """Dados de exemplo para sessão"""
    return {
        "prompt_id": "test_prompt_id",
        "stage": "warmup",
        "status": "pending",
        "timestamp": "2024-01-01T00:00:00Z",
        "log": ["Test log entry"]
    }

@pytest.fixture
def sample_pin_data():
    """Dados de exemplo para pin"""
    return {
        "prompt_id": "test_prompt_id",
        "image_url": "https://example.com/image.jpg",
        "pin_url": "https://pinterest.com/pin/123",
        "title": "Test Pin",
        "description": "Test description",
        "match_score": 0.8,
        "status": "approved",
        "ai_explanation": "Test explanation"
    }

@pytest.fixture
def mock_logger():
    """Mock do logger structlog"""
    mock_logger = MagicMock()
    # Configurar métodos do logger para não falhar
    mock_logger.info = MagicMock()
    mock_logger.error = MagicMock()
    mock_logger.warning = MagicMock()
    mock_logger.debug = MagicMock()
    mock_logger.bind = MagicMock(return_value=mock_logger)
    return mock_logger

@pytest.fixture
def mock_clip_model():
    """Mock do modelo CLIP"""
    mock_model = MagicMock()
    mock_preprocess = MagicMock()
    
    # Mock de embeddings
    mock_image_features = MagicMock()
    mock_image_features.norm.return_value = MagicMock()
    mock_text_features = MagicMock()
    mock_text_features.norm.return_value = MagicMock()
    
    mock_model.encode_image.return_value = mock_image_features
    mock_model.encode_text.return_value = mock_text_features
    
    return mock_model, mock_preprocess

@pytest.fixture
def mock_blip_model():
    """Mock do modelo BLIP"""
    mock_processor = MagicMock()
    mock_model = MagicMock()
    
    # Mock de geração de caption
    mock_output = MagicMock()
    mock_processor.decode.return_value = "a cozy bedroom with minimalist decor"
    
    return mock_processor, mock_model

@pytest.fixture
def mock_gemini_model():
    """Mock do modelo Gemini"""
    mock_model = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "This image shows a boho minimalist bedroom with a score of 0.85"
    mock_model.generate_content.return_value = mock_response
    
    return mock_model
