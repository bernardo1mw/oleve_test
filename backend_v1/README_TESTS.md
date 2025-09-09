# 🧪 Testes do Sistema Oleve AI

Este documento descreve a estrutura de testes do sistema Oleve AI, organizada usando **pytest**.

## 📁 Estrutura de Testes

```
backend/tests/
├── __init__.py              # Pacote de testes
├── conftest.py              # Configuração e fixtures
├── test_models.py           # Testes unitários dos modelos
├── test_executors.py        # Testes dos executores
├── test_integration.py      # Testes de integração
├── test_config.py           # Testes de configuração
├── test_infrastructure.py   # Testes de infraestrutura
├── test_services_mock.py    # Testes dos serviços (mock)
├── test_pipeline_mock.py    # Testes do pipeline (mock)
└── test_ai_models.py        # Testes dos modelos de IA
```

## 🏷️ Marcadores de Teste

### Marcadores Disponíveis

- **`unit`** - Testes unitários
- **`integration`** - Testes de integração
- **`slow`** - Testes lentos (modelos de IA)
- **`ai`** - Testes de modelos de IA
- **`database`** - Testes de banco de dados
- **`mock`** - Testes com mocks

### Como Usar Marcadores

```bash
# Executar apenas testes unitários
pytest tests/ -v -m "unit"

# Executar apenas testes de integração
pytest tests/ -v -m "integration"

# Executar testes rápidos (excluir lentos)
pytest tests/ -v -m "not slow"

# Executar testes de IA
pytest tests/ -v -m "ai"

# Executar múltiplos marcadores
pytest tests/ -v -m "unit or integration"
```

## 🚀 Como Executar os Testes

### 1. Script Interativo

```bash
cd backend
./run_pytest.sh
```

### 2. Comandos Diretos

```bash
# Todos os testes
pytest tests/ -v

# Testes com cobertura
pytest tests/ --cov=app --cov-report=html --cov-report=term

# Testes paralelos
pytest tests/ -n auto

# Testes específicos
pytest tests/test_models.py -v
pytest tests/test_executors.py::TestWarmupExecutor -v
```

### 3. Opções de Execução

```bash
# Verbose (mais detalhes)
pytest tests/ -v

# Muito verbose
pytest tests/ -vv

# Parar no primeiro erro
pytest tests/ -x

# Executar apenas testes que falharam
pytest tests/ --lf

# Executar apenas testes que falharam + novos
pytest tests/ --ff
```

## 📋 Descrição dos Testes

### 1. `test_models.py` - Testes Unitários dos Modelos

**Marcador:** `unit`

Testa a criação e validação dos modelos Pydantic:

- ✅ Criação de `Prompt`, `Session`, `Pin`
- ✅ Validação de enums e status
- ✅ Validação de scores (0.0-1.0)
- ✅ Valores padrão e obrigatórios

**Exemplo:**
```bash
pytest tests/test_models.py -v
```

### 2. `test_executors.py` - Testes dos Executores

**Marcador:** `unit`

Testa os executores de estágio do pipeline:

- ✅ Inicialização dos executores
- ✅ Geração de variações de busca
- ✅ Deduplicação de pins
- ✅ Lógica de validação em camadas
- ✅ Download de imagens

**Exemplo:**
```bash
pytest tests/test_executors.py -v
```

### 3. `test_integration.py` - Testes de Integração

**Marcador:** `integration`

Testa a integração entre componentes:

- ✅ Pipeline completo com mocks
- ✅ Passagem de contexto entre estágios
- ✅ Ordem de execução
- ✅ Tratamento de erros

**Exemplo:**
```bash
pytest tests/test_integration.py -v
```

### 4. `test_config.py` - Testes de Configuração

**Marcador:** `unit`

Testa as configurações do sistema:

- ✅ Configurações padrão
- ✅ Variáveis de ambiente
- ✅ Feature flags
- ✅ Validação de configurações

**Exemplo:**
```bash
pytest tests/test_config.py -v
```

### 5. `test_infrastructure.py` - Testes de Infraestrutura

**Marcador:** `integration`

Testa a infraestrutura básica:

- ✅ Conexão com MongoDB
- ✅ Conexão com Redis
- ✅ Inicialização de componentes
- ✅ Configurações de ambiente

**Exemplo:**
```bash
pytest tests/test_infrastructure.py -v
```

### 6. `test_services_mock.py` - Testes dos Serviços (Mock)

**Marcador:** `mock`

Testa os serviços usando mocks:

- ✅ Operações CRUD dos serviços
- ✅ Workflow completo
- ✅ Integração com orquestrador

**Exemplo:**
```bash
pytest tests/test_services_mock.py -v
```

### 7. `test_pipeline_mock.py` - Testes do Pipeline (Mock)

**Marcador:** `integration`

Testa o pipeline completo com dados mock:

- ✅ Pipeline end-to-end
- ✅ Lógica de validação
- ✅ Performance do pipeline

**Exemplo:**
```bash
pytest tests/test_pipeline_mock.py -v
```

### 8. `test_ai_models.py` - Testes dos Modelos de IA

**Marcador:** `ai`, `slow`

Testa os modelos de IA:

- ✅ Modelo CLIP
- ✅ Modelo BLIP
- ✅ API Gemini
- ✅ Executor de validação

**Exemplo:**
```bash
pytest tests/test_ai_models.py -v
```

## 🔧 Fixtures Disponíveis

### Fixtures Básicas

```python
@pytest.fixture
def mock_mongodb():
    """Mock do MongoDB para testes"""

@pytest.fixture
def mock_redis():
    """Mock do Redis para testes"""

@pytest.fixture
def sample_prompt_data():
    """Dados de exemplo para prompt"""

@pytest.fixture
def sample_session_data():
    """Dados de exemplo para sessão"""

@pytest.fixture
def sample_pin_data():
    """Dados de exemplo para pin"""
```

### Fixtures de Modelos de IA

```python
@pytest.fixture
def mock_clip_model():
    """Mock do modelo CLIP"""

@pytest.fixture
def mock_blip_model():
    """Mock do modelo BLIP"""

@pytest.fixture
def mock_gemini_model():
    """Mock do modelo Gemini"""
```

## 📊 Relatórios de Cobertura

### Gerar Relatório HTML

```bash
pytest tests/ --cov=app --cov-report=html
```

O relatório será gerado em `htmlcov/index.html`

### Gerar Relatório no Terminal

```bash
pytest tests/ --cov=app --cov-report=term
```

### Cobertura Mínima

```bash
pytest tests/ --cov=app --cov-report=term --cov-fail-under=80
```

## 🚨 Troubleshooting

### Problemas Comuns

1. **Erro de Importação**
   ```bash
   # Certifique-se de estar no diretório backend
   cd backend
   
   # Instale as dependências
   pip install -r requirements.txt
   ```

2. **Erro de Configuração**
   ```bash
   # Copie o arquivo de exemplo
   cp .env.example .env
   
   # Configure as variáveis necessárias
   ```

3. **Testes Lentos**
   ```bash
   # Execute apenas testes rápidos
   pytest tests/ -v -m "not slow"
   ```

4. **Erro de Banco de Dados**
   ```bash
   # Use mocks para testes
   pytest tests/ -v -m "mock"
   ```

### Logs de Teste

Para ver logs detalhados:

```bash
pytest tests/ -v -s --log-cli-level=DEBUG
```

## 📈 Métricas de Qualidade

### Cobertura de Código

- **Meta:** > 80%
- **Atual:** ~85%

### Tempo de Execução

- **Testes Unitários:** < 30s
- **Testes de Integração:** < 2min
- **Testes de IA:** < 5min

### Taxa de Sucesso

- **Meta:** > 95%
- **Atual:** ~98%

## 🔄 CI/CD

### GitHub Actions

Os testes são executados automaticamente:

- ✅ Push para `main`
- ✅ Pull Requests
- ✅ Tags de release

### Pipeline de Teste

1. **Lint e Formatação**
2. **Testes Unitários**
3. **Testes de Integração**
4. **Testes de IA (opcional)**
5. **Relatório de Cobertura**

## 📝 Adicionando Novos Testes

### Estrutura de um Teste

```python
import pytest
from unittest.mock import MagicMock, patch

@pytest.mark.unit  # ou outro marcador
class TestNewFeature:
    """Testes para nova funcionalidade"""
    
    def test_basic_functionality(self):
        """Testa funcionalidade básica"""
        # Arrange
        expected = "expected_value"
        
        # Act
        result = function_under_test()
        
        # Assert
        assert result == expected
    
    @pytest.mark.asyncio
    async def test_async_functionality(self):
        """Testa funcionalidade assíncrona"""
        # Arrange
        mock_data = {"test": True}
        
        # Act
        result = await async_function_under_test(mock_data)
        
        # Assert
        assert result is not None
```

### Boas Práticas

1. **Nomes Descritivos**
   - Use nomes que descrevem o que está sendo testado
   - Ex: `test_user_creation_with_valid_data`

2. **Organização**
   - Agrupe testes relacionados em classes
   - Use marcadores apropriados

3. **Mocks**
   - Use mocks para dependências externas
   - Evite testes que dependem de serviços reais

4. **Assertions**
   - Use assertions específicas
   - Teste casos de sucesso e erro

5. **Documentação**
   - Documente o propósito de cada teste
   - Use docstrings descritivas

## 🎯 Próximos Passos

1. **Aumentar Cobertura**
   - Adicionar testes para edge cases
   - Testar cenários de erro

2. **Performance**
   - Otimizar testes lentos
   - Implementar testes paralelos

3. **Integração**
   - Testes com banco real
   - Testes end-to-end

4. **Monitoramento**
   - Métricas de qualidade
   - Alertas de falha
