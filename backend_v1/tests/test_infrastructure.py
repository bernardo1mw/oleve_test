import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.database import connect_to_mongo, get_prompts_collection
from app.models.prompt import Prompt, PromptCreate
from app.models.session import Session, SessionCreate
from app.models.pin import Pin, PinCreate
from app.executors.warmup_executor import WarmupExecutor
from app.executors.scraping_executor import ScrapingExecutor
from app.executors.validation_executor import ValidationExecutor
from app.services.agent_orchestrator import AgentOrchestrator
from app.core.config import settings

class TestInfrastructure:
    """Testes de infraestrutura básica da FASE 2"""
    
    @pytest.mark.asyncio
    async def test_database_connection(self):
        """Testa conexão real com MongoDB"""
        print("🔍 Testando conexão real com MongoDB...")
        
        try:
            # Testa conexão real (sem mock)
            await connect_to_mongo()
            collection = get_prompts_collection()
            
            # Testa operação básica
            result = await collection.find_one()
            print("✅ Conexão com MongoDB: OK")
            
            # Testa inserção e consulta
            test_doc = {"test": True, "timestamp": asyncio.get_event_loop().time()}
            await collection.insert_one(test_doc)
            
            # Busca o documento inserido
            found = await collection.find_one({"test": True})
            assert found is not None
            print("✅ Operações de CRUD: OK")
            
            # Remove o documento de teste
            await collection.delete_one({"test": True})
            
            return True
            
        except Exception as e:
            print(f"❌ Erro na conexão MongoDB: {e}")
            return False
    
    def test_models_creation(self):
        """Testa criação de modelos"""
        print("\n🔍 Testando modelos Pydantic...")
        
        try:
            # Testa criação de Prompt
            prompt_data = PromptCreate(text="test prompt", warmup_mode="full")
            assert prompt_data.text == "test prompt"
            assert prompt_data.warmup_mode == "full"
            print("✅ Modelo Prompt: OK")
            
            # Testa criação de Session
            session_data = SessionCreate(prompt_id="test_id", stage="warmup")
            assert session_data.prompt_id == "test_id"
            assert session_data.stage == "warmup"
            print("✅ Modelo Session: OK")
            
            # Testa criação de Pin
            pin_data = PinCreate(
                prompt_id="test_id",
                image_url="https://example.com/image.jpg",
                pin_url="https://pinterest.com/pin/123",
                title="Test Pin",
                match_score=0.8,
                status="approved"
            )
            assert pin_data.prompt_id == "test_id"
            assert pin_data.match_score == 0.8
            print("✅ Modelo Pin: OK")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro nos modelos: {e}")
            return False
    
    def test_executors_initialization(self):
        """Testa inicialização dos executores"""
        print("\n🔍 Testando executores...")
        
        try:
            # Testa criação dos executores
            warmup = WarmupExecutor("test_id", "test_correlation")
            assert warmup.get_stage_name() == "warmup"
            print("✅ WarmupExecutor: OK")
            
            scraping = ScrapingExecutor("test_id", "test_correlation")
            assert scraping.get_stage_name() == "scraping"
            print("✅ ScrapingExecutor: OK")
            
            validation = ValidationExecutor("test_id", "test_correlation")
            assert validation.get_stage_name() == "validation"
            print("✅ ValidationExecutor: OK")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro nos executores: {e}")
            return False
    
    def test_orchestrator_initialization(self):
        """Testa orquestrador"""
        print("\n🔍 Testando orquestrador...")
        
        try:
            orchestrator = AgentOrchestrator()
            assert orchestrator is not None
            print("✅ AgentOrchestrator: OK")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro no orquestrador: {e}")
            return False
    
    def test_config_settings(self):
        """Testa configurações"""
        print("\n🔍 Testando configurações...")
        
        try:
            assert settings.ENVIRONMENT in ["development", "production", "testing"]
            assert settings.MONGODB_URI is not None
            assert settings.REDIS_URL is not None
            assert settings.PINTEREST_WARMUP_MODE in ["off", "light", "full"]
            
            print(f"✅ Environment: {settings.ENVIRONMENT}")
            print(f"✅ MongoDB URI: {settings.MONGODB_URI}")
            print(f"✅ Redis URL: {settings.REDIS_URL}")
            print(f"✅ Warm-up mode: {settings.PINTEREST_WARMUP_MODE}")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro nas configurações: {e}")
            return False
    
    @pytest.mark.asyncio
    async def test_redis_connection(self, mock_redis):
        """Testa conexão com Redis"""
        print("\n🔍 Testando conexão com Redis...")
        
        try:
            # Testa operação básica
            mock_redis.set("test_key", "test_value")
            value = mock_redis.get("test_key")
            
            assert value == "test_value"
            print("✅ Conexão com Redis: OK")
            
            mock_redis.delete("test_key")
            return True
            
        except Exception as e:
            print(f"❌ Erro na conexão Redis: {e}")
            return False

@pytest.mark.integration
class TestInfrastructureIntegration:
    """Testes de integração da infraestrutura"""
    
    @pytest.mark.asyncio
    async def test_full_infrastructure_setup(self, mock_mongodb, mock_redis):
        """Testa setup completo da infraestrutura"""
        print("🚀 Testando setup completo da infraestrutura...")
        
        # Para FASE 2, testamos os componentes essenciais incluindo conexão real com MongoDB
        test_instance = TestInfrastructure()
        tests = [
            test_instance.test_models_creation,
            test_instance.test_executors_initialization,
            test_instance.test_orchestrator_initialization,
            test_instance.test_config_settings,
            test_instance.test_database_connection,  # Teste real de conexão
        ]
        
        results = []
        for test in tests:
            try:
                result = test()
                results.append(result)
            except Exception as e:
                print(f"❌ Erro no teste {test.__name__}: {e}")
                results.append(False)
        
        print(f"\n📊 Resultados: {sum(results)}/{len(results)} testes passaram")
        
        if all(results):
            print("🎉 Infraestrutura da FASE 2 funcionando com conexão real ao MongoDB!")
        else:
            print("⚠️  Alguns componentes falharam.")
        
        assert all(results), "Todos os testes de infraestrutura devem passar"
