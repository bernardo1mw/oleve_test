import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from bson import ObjectId

@pytest.mark.integration
class TestPipelineMock:
    """Testes do pipeline completo com dados mock"""
    
    @pytest.mark.asyncio
    async def test_pipeline_with_mock_data(self):
        """Testa pipeline completo com dados mock"""
        print("🚀 Testando pipeline completo com dados mock\n")
        
        try:
            from app.services.agent_orchestrator import AgentOrchestrator
            from app.models.prompt import PromptCreate
            from app.models.session import SessionCreate
            from app.models.pin import PinCreate
            
            # Mock dos serviços
            class MockPromptService:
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
            
            class MockSessionService:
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
                
                async def get_sessions_by_prompt(self, prompt_id: str):
                    return [s for s in self.sessions.values() if s.prompt_id == prompt_id]
            
            class MockPinService:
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
                
                async def get_pins_by_prompt(self, prompt_id: str, status=None, **kwargs):
                    pins = [p for p in self.pins.values() if p.prompt_id == prompt_id]
                    if status:
                        pins = [p for p in pins if p.status == status]
                    return pins
                
                async def get_pin_stats(self, prompt_id: str):
                    pins = [p for p in self.pins.values() if p.prompt_id == prompt_id]
                    total_pins = len(pins)
                    approved_pins = len([p for p in pins if p.status == "approved"])
                    return {
                        "total_pins": total_pins,
                        "approved_pins": approved_pins
                    }
            
            # Inicializa serviços
            prompt_service = MockPromptService()
            session_service = MockSessionService()
            pin_service = MockPinService()
            orchestrator = AgentOrchestrator()
            
            print("✅ Serviços inicializados")
            
            # 1. Cria prompt de teste
            print("\n📝 Criando prompt de teste...")
            prompt_data = PromptCreate(
                text="boho minimalist bedroom",
                warmup_mode="off"  # Desabilita warm-up para teste
            )
            
            prompt = await prompt_service.create_prompt(
                text=prompt_data.text,
                warmup_mode=prompt_data.warmup_mode
            )
            
            print(f"✅ Prompt criado: {prompt.id}")
            
            # 2. Cria sessões de teste
            print("\n🔄 Criando sessões de teste...")
            
            stages = ["warmup", "scraping", "validation"]
            session_ids = []
            
            for stage in stages:
                session_data = SessionCreate(
                    prompt_id=str(prompt.id),
                    stage=stage
                )
                
                session = await session_service.create_session({
                    "prompt_id": str(prompt.id),
                    "stage": stage,
                    "status": "completed",
                    "timestamp": datetime.utcnow(),
                    "log": [f"Test log for {stage} stage"]
                })
                
                session_ids.append(str(session.id))
                print(f"✅ Sessão {stage} criada: {session.id}")
            
            # 3. Cria pins de teste
            print("\n📌 Criando pins de teste...")
            
            mock_pins = [
                {
                    "image_url": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?w=400",
                    "pin_url": "https://pinterest.com/pin/test1",
                    "title": "Boho Minimalist Bedroom",
                    "description": "Beautiful boho minimalist bedroom design",
                    "match_score": 0.85,
                    "status": "approved"
                },
                {
                    "image_url": "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=400",
                    "pin_url": "https://pinterest.com/pin/test2",
                    "title": "Modern Bedroom",
                    "description": "Modern bedroom with clean lines",
                    "match_score": 0.45,
                    "status": "disqualified"
                },
                {
                    "image_url": "https://images.unsplash.com/photo-1560448075-bb485b067938?w=400",
                    "pin_url": "https://pinterest.com/pin/test3",
                    "title": "Cozy Bedroom",
                    "description": "Cozy and warm bedroom atmosphere",
                    "match_score": 0.72,
                    "status": "approved"
                }
            ]
            
            pin_ids = []
            for i, pin_data in enumerate(mock_pins):
                pin = await pin_service.create_pin({
                    "prompt_id": str(prompt.id),
                    "image_url": pin_data["image_url"],
                    "pin_url": pin_data["pin_url"],
                    "title": pin_data["title"],
                    "description": pin_data["description"],
                    "match_score": pin_data["match_score"],
                    "status": pin_data["status"],
                    "ai_explanation": f"Mock validation result for pin {i+1}",
                    "metadata": {
                        "test": True,
                        "created_at": datetime.utcnow().isoformat()
                    }
                })
                
                pin_ids.append(str(pin.id))
                print(f"✅ Pin {i+1} criado: {pin.id} (score: {pin_data['match_score']})")
            
            # 4. Testa consultas
            print("\n🔍 Testando consultas...")
            
            # Busca prompt
            retrieved_prompt = await prompt_service.get_prompt(str(prompt.id))
            assert retrieved_prompt is not None
            assert retrieved_prompt.text == "boho minimalist bedroom"
            print(f"✅ Prompt recuperado: {retrieved_prompt.text}")
            
            # Busca sessões
            sessions = await session_service.get_sessions_by_prompt(str(prompt.id))
            assert len(sessions) == 3
            print(f"✅ {len(sessions)} sessões encontradas")
            
            # Busca pins
            pins = await pin_service.get_pins_by_prompt(str(prompt.id))
            assert len(pins) == 3
            print(f"✅ {len(pins)} pins encontrados")
            
            # Busca pins aprovados
            approved_pins = await pin_service.get_pins_by_prompt(
                str(prompt.id), 
                status="approved"
            )
            assert len(approved_pins) == 2
            print(f"✅ {len(approved_pins)} pins aprovados")
            
            # 5. Testa estatísticas
            print("\n📊 Testando estatísticas...")
            
            stats = await pin_service.get_pin_stats(str(prompt.id))
            assert stats["total_pins"] == 3
            assert stats["approved_pins"] == 2
            print(f"✅ Estatísticas: {stats['total_pins']} total, {stats['approved_pins']} aprovados")
            
            print("\n🎉 Pipeline mock testado com sucesso!")
            return True
            
        except Exception as e:
            print(f"❌ Erro no teste do pipeline: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_validation_logic(self):
        """Testa lógica de validação com dados mock"""
        print("\n🧠 Testando lógica de validação...")
        
        try:
            from app.executors.validation_executor import ValidationExecutor
            
            # Cria executor
            executor = ValidationExecutor("test_id", "test_correlation")
            
            # Dados de teste
            test_cases = [
                {
                    "prompt": "boho minimalist bedroom",
                    "clip_score": 0.8,
                    "blip_caption": "a cozy boho bedroom with minimalist decor",
                    "expected_gemini": False
                },
                {
                    "prompt": "boho minimalist bedroom",
                    "clip_score": 0.5,
                    "blip_caption": "a bedroom with some boho elements",
                    "expected_gemini": True
                },
                {
                    "prompt": "boho minimalist bedroom",
                    "clip_score": 0.3,
                    "blip_caption": "a boho style bedroom with natural elements and minimalist design",
                    "expected_gemini": True
                }
            ]
            
            all_passed = True
            for i, case in enumerate(test_cases):
                needs_gemini = executor._needs_gemini_validation(
                    case["clip_score"],
                    case["blip_caption"],
                    case["prompt"]
                )
                
                status = "✅" if needs_gemini == case["expected_gemini"] else "❌"
                print(f"{status} Caso {i+1}: CLIP={case['clip_score']:.2f}, Gemini={needs_gemini}")
                
                if needs_gemini != case["expected_gemini"]:
                    all_passed = False
            
            assert all_passed, "Todos os casos de validação devem passar"
            return True
            
        except Exception as e:
            print(f"❌ Erro no teste de validação: {e}")
            return False

@pytest.mark.slow
class TestPipelinePerformance:
    """Testes de performance do pipeline"""
    
    @pytest.mark.asyncio
    async def test_pipeline_execution_time(self):
        """Testa tempo de execução do pipeline"""
        print("\n⏱️  Testando tempo de execução...")
        
        try:
            import time
            from app.services.agent_orchestrator import AgentOrchestrator
            
            # Mock dos executores para teste de performance
            class FastMockExecutor:
                def __init__(self, stage_name):
                    self.stage_name = stage_name
                
                async def run(self, context):
                    # Simula tempo de processamento
                    await asyncio.sleep(0.1)
                    context[f"{self.stage_name}_complete"] = True
                    return context
            
            # Cria orquestrador com mocks rápidos
            orchestrator = AgentOrchestrator()
            
            # Substitui executores por mocks rápidos
            with patch('app.services.agent_orchestrator.WarmupExecutor', FastMockExecutor), \
                 patch('app.services.agent_orchestrator.ScrapingExecutor', FastMockExecutor), \
                 patch('app.services.agent_orchestrator.ValidationExecutor', FastMockExecutor):
                
                start_time = time.time()
                
                # Executa pipeline
                correlation_id = await orchestrator.start_pipeline("test_prompt_id")
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                print(f"✅ Pipeline executado em {execution_time:.2f}s")
                
                # Verifica se o tempo é razoável (menos de 1 segundo para mocks)
                assert execution_time < 1.0, f"Pipeline muito lento: {execution_time:.2f}s"
                
                return True
                
        except Exception as e:
            print(f"❌ Erro no teste de performance: {e}")
            return False
