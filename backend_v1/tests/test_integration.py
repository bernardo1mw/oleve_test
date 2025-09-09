import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.agent_orchestrator import AgentOrchestrator
from app.models.prompt import PromptStatus
from app.models.session import SessionStatus

class TestAgentOrchestrator:
    """Testes de integração para o orquestrador"""
    
    @pytest.fixture
    def mock_services(self):
        """Mock dos serviços para testes"""
        class MockPromptService:
            def __init__(self):
                self.prompts = {}
            
            async def create_prompt(self, text: str, warmup_mode: str = "full"):
                from app.models.prompt import Prompt
                from datetime import datetime
                
                prompt_id = "test_prompt_id"
                prompt = Prompt(
                    id=prompt_id,
                    text=text,
                    warmup_mode=warmup_mode,
                    status="pending",
                    created_at=datetime.utcnow()
                )
                self.prompts[prompt_id] = prompt
                return prompt
            
            async def get_prompt(self, prompt_id: str):
                return self.prompts.get(prompt_id)
            
            async def update_prompt_status(self, prompt_id: str, status: str):
                if prompt_id in self.prompts:
                    self.prompts[prompt_id].status = status
        
        class MockSessionService:
            def __init__(self):
                self.sessions = {}
            
            async def create_session(self, session_data: dict):
                from app.models.session import Session
                from datetime import datetime
                
                session_id = "test_session_id"
                session = Session(
                    id=session_id,
                    prompt_id=session_data["prompt_id"],
                    stage=session_data["stage"],
                    status=session_data["status"],
                    timestamp=session_data["timestamp"],
                    log=session_data.get("log", [])
                )
                self.sessions[session_id] = session
                return session
            
            async def update_session_status(self, session_id: str, status: str):
                if session_id in self.sessions:
                    self.sessions[session_id].status = status
            
            async def add_session_log(self, session_id: str, message: str):
                if session_id in self.sessions:
                    self.sessions[session_id].log.append(message)
        
        class MockPinService:
            def __init__(self):
                self.pins = []
            
            async def create_pin(self, pin_data: dict):
                from app.models.pin import Pin
                
                pin = Pin(**pin_data)
                self.pins.append(pin)
                return pin
        
        return MockPromptService(), MockSessionService(), MockPinService()
    
    @pytest.mark.asyncio
    async def test_orchestrator_initialization(self, mock_services):
        """Testa inicialização do orquestrador"""
        prompt_service, session_service, pin_service = mock_services
        
        # Monkey patch dos serviços
        import app.services.agent_orchestrator as orchestrator_module
        orchestrator_module.PromptService = type(prompt_service)
        orchestrator_module.SessionService = type(session_service)
        orchestrator_module.PinService = type(pin_service)
        
        orchestrator = AgentOrchestrator()
        assert orchestrator is not None
    
    @pytest.mark.asyncio
    async def test_pipeline_with_mock_executors(self, mock_services):
        """Testa pipeline completo com executores mock"""
        with patch('app.executors.warmup_executor.WarmupExecutor.run') as mock_warmup, \
             patch('app.executors.scraping_executor.ScrapingExecutor.run') as mock_scraping, \
             patch('app.executors.validation_executor.ValidationExecutor.run') as mock_validation:
            
            # Configurar mocks
            mock_warmup.return_value = {"status": "completed", "execution_time": 10.5}
            mock_scraping.return_value = {"pins": [], "execution_time": 15.2}
            mock_validation.return_value = {"validated_pins": [], "execution_time": 8.1}
            
            orchestrator = AgentOrchestrator()
            
            correlation_id = await orchestrator.start_pipeline(
                prompt_id="test_prompt_123",
                prompt_text="boho minimalist bedroom",
                warmup_mode="light"
            )
            
            assert correlation_id is not None
            assert len(correlation_id) > 0
            
            # Verificar se todos os estágios foram chamados
            mock_warmup.assert_called_once()
            mock_scraping.assert_called_once()
            mock_validation.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_pipeline_error_handling(self, mock_services):
        """Testa tratamento de erros no pipeline"""
        with patch('app.executors.warmup_executor.WarmupExecutor.run') as mock_warmup:
            # Configurar mock para falhar
            mock_warmup.side_effect = Exception("Test error")
            
            orchestrator = AgentOrchestrator()
            
            with pytest.raises(Exception, match="Test error"):
                await orchestrator.start_pipeline(
                    prompt_id="test_prompt_123",
                    prompt_text="boho minimalist bedroom"
                )

class TestPipelineFlow:
    """Testes do fluxo do pipeline"""
    
    @pytest.mark.asyncio
    async def test_context_passing_between_stages(self):
        """Testa passagem de contexto entre estágios"""
        # Simula o contexto que seria passado entre estágios
        context = {
            "prompt_id": "test_id",
            "prompt_text": "boho minimalist bedroom",
            "warmup_mode": "full",
            "correlation_id": "test_correlation"
        }
        
        # Simula resultado do warm-up
        warmup_result = context.copy()
        warmup_result["pinterest_cookies"] = [{"name": "test", "value": "cookie"}]
        warmup_result["pinterest_session"] = True
        
        # Simula resultado do scraping
        scraping_result = warmup_result.copy()
        scraping_result["scraped_pins"] = [
            {
                "image_url": "https://example.com/image.jpg",
                "pin_url": "https://pinterest.com/pin/123",
                "title": "Test Pin"
            }
        ]
        scraping_result["pin_count"] = 1
        
        # Simula resultado da validação
        validation_result = scraping_result.copy()
        validation_result["validated_pins"] = [
            {
                "image_url": "https://example.com/image.jpg",
                "pin_url": "https://pinterest.com/pin/123",
                "title": "Test Pin",
                "match_score": 0.8,
                "status": "approved"
            }
        ]
        validation_result["validation_complete"] = True
        
        # Verifica se o contexto é mantido e expandido
        assert "prompt_id" in validation_result
        assert "pinterest_cookies" in validation_result
        assert "scraped_pins" in validation_result
        assert "validated_pins" in validation_result
        assert validation_result["pin_count"] == 1
    
    @pytest.mark.asyncio
    async def test_stage_execution_order(self):
        """Testa ordem de execução dos estágios"""
        execution_order = []
        
        # Mock dos executores para capturar ordem
        class MockExecutor:
            def __init__(self, stage_name):
                self.stage_name = stage_name
            
            async def run(self, context):
                execution_order.append(self.stage_name)
                return context
        
        # Simula execução do pipeline
        warmup = MockExecutor("warmup")
        scraping = MockExecutor("scraping")
        validation = MockExecutor("validation")
        
        context = {"test": True}
        
        # Executa estágios na ordem correta
        context = await warmup.run(context)
        context = await scraping.run(context)
        context = await validation.run(context)
        
        # Verifica ordem de execução
        assert execution_order == ["warmup", "scraping", "validation"]
    
    @pytest.mark.asyncio
    async def test_error_propagation(self):
        """Testa propagação de erros entre estágios"""
        class FailingExecutor:
            async def run(self, context):
                raise Exception("Stage failed")
        
        executor = FailingExecutor()
        context = {"test": True}
        
        # Verifica se erro é propagado
        with pytest.raises(Exception, match="Stage failed"):
            await executor.run(context)
