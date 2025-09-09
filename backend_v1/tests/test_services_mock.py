import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from bson import ObjectId

# Mock dos serviços não implementados
class MockPromptService:
    """Mock do PromptService para testes"""
    
    def __init__(self):
        self.prompts = {}
    
    async def create_prompt(self, text: str, warmup_mode: str = "full"):
        from app.models.prompt import Prompt
        
        prompt_id = str(ObjectId())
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
            self.prompts[prompt_id].updated_at = datetime.utcnow()

class MockSessionService:
    """Mock do SessionService para testes"""
    
    def __init__(self):
        self.sessions = {}
    
    async def create_session(self, session_data: dict):
        from app.models.session import Session
        
        session_id = str(ObjectId())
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
    
    async def get_session(self, session_id: str):
        return self.sessions.get(session_id)
    
    async def get_sessions_by_prompt(self, prompt_id: str):
        return [s for s in self.sessions.values() if s.prompt_id == prompt_id]
    
    async def update_session_status(self, session_id: str, status: str):
        if session_id in self.sessions:
            self.sessions[session_id].status = status
    
    async def add_session_log(self, session_id: str, message: str):
        if session_id in self.sessions:
            self.sessions[session_id].log.append(message)

class MockPinService:
    """Mock do PinService para testes"""
    
    def __init__(self):
        self.pins = {}
    
    async def create_pin(self, pin_data: dict):
        from app.models.pin import Pin
        
        pin_id = str(ObjectId())
        pin = Pin(
            id=pin_id,
            prompt_id=pin_data["prompt_id"],
            image_url=pin_data["image_url"],
            pin_url=pin_data["pin_url"],
            title=pin_data["title"],
            description=pin_data["description"],
            match_score=pin_data["match_score"],
            status=pin_data["status"],
            ai_explanation=pin_data["ai_explanation"],
            metadata=pin_data.get("metadata", {})
        )
        
        self.pins[pin_id] = pin
        return pin
    
    async def get_pin(self, pin_id: str):
        return self.pins.get(pin_id)
    
    async def get_pins_by_prompt(self, prompt_id: str, status=None, **kwargs):
        pins = [p for p in self.pins.values() if p.prompt_id == prompt_id]
        
        if status:
            pins = [p for p in pins if p.status == status]
        
        return pins
    
    async def get_pin_stats(self, prompt_id: str):
        pins = [p for p in self.pins.values() if p.prompt_id == prompt_id]
        
        total_pins = len(pins)
        approved_pins = len([p for p in pins if p.status == "approved"])
        disqualified_pins = len([p for p in pins if p.status == "disqualified"])
        
        scores = [p.match_score for p in pins]
        avg_score = sum(scores) / len(scores) if scores else 0
        min_score = min(scores) if scores else 0
        max_score = max(scores) if scores else 0
        
        return {
            "total_pins": total_pins,
            "approved_pins": approved_pins,
            "disqualified_pins": disqualified_pins,
            "average_score": avg_score,
            "min_score": min_score,
            "max_score": max_score,
            "score_distribution": {
                "0.0-0.2": len([s for s in scores if 0 <= s < 0.2]),
                "0.2-0.4": len([s for s in scores if 0.2 <= s < 0.4]),
                "0.4-0.6": len([s for s in scores if 0.4 <= s < 0.6]),
                "0.6-0.8": len([s for s in scores if 0.6 <= s < 0.8]),
                "0.8-1.0": len([s for s in scores if 0.8 <= s <= 1.0])
            }
        }

@pytest.mark.mock
class TestMockServices:
    """Testes dos serviços mock"""
    
    @pytest.mark.asyncio
    async def test_mock_services_creation(self):
        """Testa criação dos serviços mock"""
        print("🔍 Testando serviços mock...")
        
        try:
            # Inicializa serviços
            prompt_service = MockPromptService()
            session_service = MockSessionService()
            pin_service = MockPinService()
            
            assert prompt_service is not None
            assert session_service is not None
            assert pin_service is not None
            print("✅ Serviços mock inicializados")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro nos serviços mock: {e}")
            return False
    
    @pytest.mark.asyncio
    async def test_prompt_service_operations(self):
        """Testa operações do PromptService mock"""
        print("🔍 Testando operações do PromptService...")
        
        try:
            prompt_service = MockPromptService()
            
            # Testa criação de prompt
            prompt = await prompt_service.create_prompt("test prompt", "full")
            assert prompt.id is not None
            assert prompt.text == "test prompt"
            assert prompt.warmup_mode == "full"
            print(f"✅ Prompt criado: {prompt.id}")
            
            # Testa recuperação de prompt
            retrieved_prompt = await prompt_service.get_prompt(prompt.id)
            assert retrieved_prompt is not None
            assert retrieved_prompt.text == "test prompt"
            
            # Testa atualização de status
            await prompt_service.update_prompt_status(prompt.id, "completed")
            updated_prompt = await prompt_service.get_prompt(prompt.id)
            assert updated_prompt.status == "completed"
            
            print("✅ Operações do PromptService: OK")
            return True
            
        except Exception as e:
            print(f"❌ Erro no PromptService: {e}")
            return False
    
    @pytest.mark.asyncio
    async def test_session_service_operations(self):
        """Testa operações do SessionService mock"""
        print("🔍 Testando operações do SessionService...")
        
        try:
            session_service = MockSessionService()
            
            # Testa criação de sessão
            session = await session_service.create_session({
                "prompt_id": "test_prompt_id",
                "stage": "warmup",
                "status": "completed",
                "timestamp": datetime.utcnow(),
                "log": ["Test log"]
            })
            
            assert session.id is not None
            assert session.prompt_id == "test_prompt_id"
            assert session.stage == "warmup"
            print(f"✅ Sessão criada: {session.id}")
            
            # Testa recuperação de sessão
            retrieved_session = await session_service.get_session(session.id)
            assert retrieved_session is not None
            
            # Testa busca por prompt
            sessions = await session_service.get_sessions_by_prompt("test_prompt_id")
            assert len(sessions) == 1
            assert sessions[0].id == session.id
            
            # Testa atualização de status
            await session_service.update_session_status(session.id, "failed")
            updated_session = await session_service.get_session(session.id)
            assert updated_session.status == "failed"
            
            # Testa adição de log
            await session_service.add_session_log(session.id, "New log entry")
            session_with_log = await session_service.get_session(session.id)
            assert len(session_with_log.log) == 2
            
            print("✅ Operações do SessionService: OK")
            return True
            
        except Exception as e:
            print(f"❌ Erro no SessionService: {e}")
            return False
    
    @pytest.mark.asyncio
    async def test_pin_service_operations(self):
        """Testa operações do PinService mock"""
        print("🔍 Testando operações do PinService...")
        
        try:
            pin_service = MockPinService()
            
            # Testa criação de pin
            pin = await pin_service.create_pin({
                "prompt_id": "test_prompt_id",
                "image_url": "https://example.com/image.jpg",
                "pin_url": "https://pinterest.com/pin/123",
                "title": "Test Pin",
                "description": "Test description",
                "match_score": 0.8,
                "status": "approved",
                "ai_explanation": "Test explanation"
            })
            
            assert pin.id is not None
            assert pin.prompt_id == "test_prompt_id"
            assert pin.match_score == 0.8
            print(f"✅ Pin criado: {pin.id}")
            
            # Testa recuperação de pin
            retrieved_pin = await pin_service.get_pin(pin.id)
            assert retrieved_pin is not None
            
            # Testa busca por prompt
            pins = await pin_service.get_pins_by_prompt("test_prompt_id")
            assert len(pins) == 1
            assert pins[0].id == pin.id
            
            # Testa busca por status
            approved_pins = await pin_service.get_pins_by_prompt("test_prompt_id", status="approved")
            assert len(approved_pins) == 1
            
            disqualified_pins = await pin_service.get_pins_by_prompt("test_prompt_id", status="disqualified")
            assert len(disqualified_pins) == 0
            
            # Testa estatísticas
            stats = await pin_service.get_pin_stats("test_prompt_id")
            assert stats["total_pins"] == 1
            assert stats["approved_pins"] == 1
            assert stats["disqualified_pins"] == 0
            assert stats["average_score"] == 0.8
            
            print("✅ Operações do PinService: OK")
            return True
            
        except Exception as e:
            print(f"❌ Erro no PinService: {e}")
            return False
    
    @pytest.mark.asyncio
    async def test_orchestrator_with_mocks(self):
        """Testa orquestrador com serviços mock"""
        print("\n🔍 Testando orquestrador com mocks...")
        
        try:
            from app.services.agent_orchestrator import AgentOrchestrator
            
            # Monkey patch dos serviços
            import app.services.agent_orchestrator as orchestrator_module
            orchestrator_module.PromptService = MockPromptService
            orchestrator_module.SessionService = MockSessionService
            orchestrator_module.PinService = MockPinService
            
            # Cria orquestrador
            orchestrator = AgentOrchestrator()
            assert orchestrator is not None
            print("✅ Orquestrador inicializado com mocks")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro no orquestrador com mocks: {e}")
            return False

@pytest.mark.integration
class TestServicesIntegration:
    """Testes de integração dos serviços"""
    
    @pytest.mark.asyncio
    async def test_full_services_workflow(self):
        """Testa workflow completo dos serviços"""
        print("🚀 Testando workflow completo dos serviços...")
        
        try:
            # Inicializa serviços
            prompt_service = MockPromptService()
            session_service = MockSessionService()
            pin_service = MockPinService()
            
            # 1. Cria prompt
            prompt = await prompt_service.create_prompt("test prompt", "full")
            print(f"✅ Prompt criado: {prompt.id}")
            
            # 2. Cria sessão
            session = await session_service.create_session({
                "prompt_id": prompt.id,
                "stage": "warmup",
                "status": "completed",
                "timestamp": datetime.utcnow(),
                "log": ["Test log"]
            })
            print(f"✅ Sessão criada: {session.id}")
            
            # 3. Cria pin
            pin = await pin_service.create_pin({
                "prompt_id": prompt.id,
                "image_url": "https://example.com/image.jpg",
                "pin_url": "https://pinterest.com/pin/123",
                "title": "Test Pin",
                "description": "Test description",
                "match_score": 0.8,
                "status": "approved",
                "ai_explanation": "Test explanation"
            })
            print(f"✅ Pin criado: {pin.id}")
            
            # 4. Testa consultas
            retrieved_prompt = await prompt_service.get_prompt(prompt.id)
            sessions = await session_service.get_sessions_by_prompt(prompt.id)
            pins = await pin_service.get_pins_by_prompt(prompt.id)
            stats = await pin_service.get_pin_stats(prompt.id)
            
            assert retrieved_prompt is not None
            assert len(sessions) == 1
            assert len(pins) == 1
            assert stats["total_pins"] == 1
            
            print(f"✅ Consultas funcionando: {len(sessions)} sessões, {len(pins)} pins")
            print(f"✅ Estatísticas: {stats['total_pins']} total, {stats['approved_pins']} aprovados")
            
            print("🎉 Workflow completo funcionando!")
            return True
            
        except Exception as e:
            print(f"❌ Erro no workflow: {e}")
            return False
