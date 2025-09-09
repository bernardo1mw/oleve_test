import pytest
from datetime import datetime
from app.models.prompt import Prompt, PromptCreate, PromptStatus
from app.models.session import Session, SessionCreate, SessionStage, SessionStatus
from app.models.pin import Pin, PinCreate, PinStatus

class TestPromptModels:
    """Testes para modelos de Prompt"""
    
    def test_prompt_create_valid(self):
        """Testa criação de PromptCreate válido"""
        data = PromptCreate(text="test prompt", warmup_mode="full")
        assert data.text == "test prompt"
        assert data.warmup_mode == "full"
    
    def test_prompt_create_default_warmup(self):
        """Testa PromptCreate com warmup_mode padrão"""
        data = PromptCreate(text="test prompt")
        assert data.warmup_mode == "full"
    
    def test_prompt_model_valid(self):
        """Testa criação de Prompt válido"""
        prompt = Prompt(
            text="test prompt",
            warmup_mode="full",
            status=PromptStatus.PENDING
        )
        assert prompt.text == "test prompt"
        assert prompt.status == PromptStatus.PENDING
        assert isinstance(prompt.created_at, datetime)
    
    def test_prompt_status_enum(self):
        """Testa enum PromptStatus"""
        assert PromptStatus.PENDING == "pending"
        assert PromptStatus.COMPLETED == "completed"
        assert PromptStatus.ERROR == "error"

class TestSessionModels:
    """Testes para modelos de Session"""
    
    def test_session_create_valid(self):
        """Testa criação de SessionCreate válido"""
        data = SessionCreate(
            prompt_id="test_id",
            stage=SessionStage.WARMUP
        )
        assert data.prompt_id == "test_id"
        assert data.stage == SessionStage.WARMUP
    
    def test_session_model_valid(self):
        """Testa criação de Session válido"""
        session = Session(
            prompt_id="test_id",
            stage=SessionStage.WARMUP,
            status=SessionStatus.PENDING,
            log=["test log"]
        )
        assert session.prompt_id == "test_id"
        assert session.stage == SessionStage.WARMUP
        assert session.status == SessionStatus.PENDING
        assert session.log == ["test log"]
        assert isinstance(session.timestamp, datetime)
    
    def test_session_stage_enum(self):
        """Testa enum SessionStage"""
        assert SessionStage.WARMUP == "warmup"
        assert SessionStage.SCRAPING == "scraping"
        assert SessionStage.VALIDATION == "validation"
    
    def test_session_status_enum(self):
        """Testa enum SessionStatus"""
        assert SessionStatus.PENDING == "pending"
        assert SessionStatus.COMPLETED == "completed"
        assert SessionStatus.FAILED == "failed"

class TestPinModels:
    """Testes para modelos de Pin"""
    
    def test_pin_create_valid(self):
        """Testa criação de PinCreate válido"""
        data = PinCreate(
            prompt_id="test_id",
            image_url="https://example.com/image.jpg",
            pin_url="https://pinterest.com/pin/123",
            title="Test Pin",
            match_score=0.8,
            status=PinStatus.APPROVED
        )
        assert data.prompt_id == "test_id"
        assert data.image_url == "https://example.com/image.jpg"
        assert data.match_score == 0.8
        assert data.status == PinStatus.APPROVED
    
    def test_pin_create_defaults(self):
        """Testa PinCreate com valores padrão"""
        data = PinCreate(
            prompt_id="test_id",
            image_url="https://example.com/image.jpg",
            pin_url="https://pinterest.com/pin/123",
            title="Test Pin",
            match_score=0.8,
            status=PinStatus.APPROVED
        )
        assert data.description == ""
        assert data.ai_explanation == ""
        assert data.metadata == {}
    
    def test_pin_model_valid(self):
        """Testa criação de Pin válido"""
        pin = Pin(
            prompt_id="test_id",
            image_url="https://example.com/image.jpg",
            pin_url="https://pinterest.com/pin/123",
            title="Test Pin",
            description="Test description",
            match_score=0.8,
            status=PinStatus.APPROVED,
            ai_explanation="Test explanation",
            metadata={"test": True}
        )
        assert pin.prompt_id == "test_id"
        assert pin.match_score == 0.8
        assert pin.status == PinStatus.APPROVED
        assert pin.metadata == {"test": True}
    
    def test_pin_score_validation(self):
        """Testa validação de score do pin"""
        # Score válido
        pin = Pin(
            prompt_id="test_id",
            image_url="https://example.com/image.jpg",
            pin_url="https://pinterest.com/pin/123",
            title="Test Pin",
            match_score=0.5,
            status=PinStatus.APPROVED
        )
        assert pin.match_score == 0.5
    
    def test_pin_score_invalid(self):
        """Testa score inválido do pin"""
        with pytest.raises(ValueError):
            Pin(
                prompt_id="test_id",
                image_url="https://example.com/image.jpg",
                pin_url="https://pinterest.com/pin/123",
                title="Test Pin",
                match_score=1.5,  # Score > 1.0
                status=PinStatus.APPROVED
            )
    
    def test_pin_status_enum(self):
        """Testa enum PinStatus"""
        assert PinStatus.APPROVED == "approved"
        assert PinStatus.DISQUALIFIED == "disqualified"
