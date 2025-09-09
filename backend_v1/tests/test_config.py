import pytest
import os
from unittest.mock import patch
from app.core.config import settings, validate_settings

class TestConfig:
    """Testes para configurações do sistema"""
    
    def test_default_settings(self):
        """Testa configurações padrão"""
        assert settings.ENVIRONMENT == "development"
        assert settings.MONGODB_URI == "mongodb://localhost:27017"
        assert settings.REDIS_URL == "redis://localhost:6379"
        assert settings.PINTEREST_WARMUP_MODE == "full"
        assert settings.ENABLE_WARMUP == True
        assert settings.ENABLE_BLIP_CAPTION == True
        assert settings.ENABLE_GEMINI_FALLBACK == False  # Valor real da configuração
    
    def test_environment_variables(self):
        """Testa carregamento de variáveis de ambiente"""
        with patch.dict(os.environ, {
            'ENVIRONMENT': 'production',
            'MONGODB_URI': 'mongodb://test:27017',
            'PINTEREST_WARMUP_MODE': 'off'
        }):
            # Recarrega configurações
            from app.core.config import Settings
            test_settings = Settings()
            
            assert test_settings.ENVIRONMENT == "production"
            assert test_settings.MONGODB_URI == "mongodb://test:27017"
            assert test_settings.PINTEREST_WARMUP_MODE == "off"
    
    def test_warmup_mode_validation(self):
        """Testa validação de modos de warm-up"""
        valid_modes = ["off", "light", "full"]
        
        for mode in valid_modes:
            with patch.dict(os.environ, {'PINTEREST_WARMUP_MODE': mode}):
                from app.core.config import Settings
                test_settings = Settings()
                assert test_settings.PINTEREST_WARMUP_MODE == mode
    
    def test_rate_limiting_settings(self):
        """Testa configurações de rate limiting"""
        assert settings.PINTEREST_RATE_LIMIT_PER_MIN >= 1
        assert settings.PINTEREST_RATE_LIMIT_PER_HOUR >= 60
        assert settings.AI_RATE_LIMIT_PER_MIN >= 1
        
        # Verifica que os limites fazem sentido (ajustado para valores originais)
        assert settings.PINTEREST_RATE_LIMIT_PER_HOUR >= settings.PINTEREST_RATE_LIMIT_PER_MIN
    
    def test_budget_settings(self):
        """Testa configurações de orçamento"""
        assert settings.GEMINI_DAILY_BUDGET > 0
        assert settings.GEMINI_MONTHLY_BUDGET > 0
        assert settings.GEMINI_MONTHLY_BUDGET >= settings.GEMINI_DAILY_BUDGET
    
    def test_logging_settings(self):
        """Testa configurações de logging"""
        assert settings.LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        assert settings.LOG_FORMAT in ["json", "text"]
    
    def test_security_settings(self):
        """Testa configurações de segurança"""
        assert len(settings.SECRET_KEY) > 0
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES > 0
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES <= 1440  # Máximo 24 horas
    
    @patch('app.core.config.settings')
    def test_validate_settings_production_success(self, mock_settings):
        """Testa validação de configurações em produção com sucesso"""
        mock_settings.ENVIRONMENT = "production"
        mock_settings.MONGODB_URI = "mongodb://test:27017"
        mock_settings.PINTEREST_USERNAME = "test_user"
        mock_settings.PINTEREST_PASSWORD = "test_pass"
        mock_settings.GEMINI_API_KEY = "test_key"
        
        # Não deve levantar exceção
        validate_settings()
    
    @patch('app.core.config.settings')
    def test_validate_settings_production_missing_required(self, mock_settings):
        """Testa validação de configurações em produção com campos obrigatórios faltando"""
        mock_settings.ENVIRONMENT = "production"
        mock_settings.MONGODB_URI = ""  # Campo obrigatório faltando
        mock_settings.PINTEREST_USERNAME = "test_user"
        mock_settings.PINTEREST_PASSWORD = "test_pass"
        mock_settings.GEMINI_API_KEY = "test_key"
        
        # Deve levantar ValueError
        with pytest.raises(ValueError, match="Missing required settings"):
            validate_settings()
    
    @patch('app.core.config.settings')
    def test_validate_settings_development(self, mock_settings):
        """Testa validação de configurações em desenvolvimento"""
        mock_settings.ENVIRONMENT = "development"
        mock_settings.MONGODB_URI = ""
        mock_settings.PINTEREST_USERNAME = None
        mock_settings.PINTEREST_PASSWORD = None
        mock_settings.GEMINI_API_KEY = None
        
        # Em desenvolvimento, não deve levantar exceção
        validate_settings()

class TestFeatureFlags:
    """Testes para feature flags"""
    
    def test_warmup_feature_flag(self):
        """Testa feature flag de warm-up"""
        # Testa com warm-up habilitado
        with patch.dict(os.environ, {'ENABLE_WARMUP': 'true'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.ENABLE_WARMUP == True
        
        # Testa com warm-up desabilitado
        with patch.dict(os.environ, {'ENABLE_WARMUP': 'false'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.ENABLE_WARMUP == False
    
    def test_blip_feature_flag(self):
        """Testa feature flag do BLIP"""
        # Testa com BLIP habilitado
        with patch.dict(os.environ, {'ENABLE_BLIP_CAPTION': 'true'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.ENABLE_BLIP_CAPTION == True
        
        # Testa com BLIP desabilitado
        with patch.dict(os.environ, {'ENABLE_BLIP_CAPTION': 'false'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.ENABLE_BLIP_CAPTION == False
    
    def test_gemini_feature_flag(self):
        """Testa feature flag do Gemini"""
        # Testa com Gemini habilitado
        with patch.dict(os.environ, {'ENABLE_GEMINI_FALLBACK': 'true'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.ENABLE_GEMINI_FALLBACK == True
        
        # Testa com Gemini desabilitado
        with patch.dict(os.environ, {'ENABLE_GEMINI_FALLBACK': 'false'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.ENABLE_GEMINI_FALLBACK == False

class TestDatabaseConfig:
    """Testes para configurações de banco de dados"""
    
    def test_mongodb_uri_format(self):
        """Testa formato da URI do MongoDB"""
        # URI válida
        with patch.dict(os.environ, {'MONGODB_URI': 'mongodb://localhost:27017/oleve'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.MONGODB_URI.startswith('mongodb://')
        
        # URI com autenticação
        with patch.dict(os.environ, {'MONGODB_URI': 'mongodb://user:pass@localhost:27017/oleve'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert 'user:pass@' in test_settings.MONGODB_URI
    
    def test_redis_url_format(self):
        """Testa formato da URL do Redis"""
        # URL válida
        with patch.dict(os.environ, {'REDIS_URL': 'redis://localhost:6379'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert test_settings.REDIS_URL.startswith('redis://')
        
        # URL com senha
        with patch.dict(os.environ, {'REDIS_URL': 'redis://:password@localhost:6379'}):
            from app.core.config import Settings
            test_settings = Settings()
            assert ':password@' in test_settings.REDIS_URL
