#!/bin/bash

# Script para verificar integridade da Clean Architecture
# Valida se todos os componentes estão funcionando corretamente

set -e

echo "🔍 Verificando integridade da Clean Architecture..."

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Função para log
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

info() {
    echo -e "${CYAN}[INFO]${NC} $1"
}

section() {
    echo -e "${PURPLE}[SECTION]${NC} $1"
}

# Verificar se estamos no diretório correto
if [ ! -f "docker-compose.dev.yml" ]; then
    error "Execute este script a partir do diretório raiz do projeto"
fi

# Função para verificar imports Python
check_python_imports() {
    section "Verificando imports Python..."
    
    log "Verificando imports da camada de domínio..."
    if PYTHONPATH=backend python3 -c "
from app.domain.entities.prompt import Prompt
from app.domain.entities.pin import Pin
from app.domain.entities.session import Session
from app.domain.value_objects.prompt_status import PromptStatus
from app.domain.value_objects.pin_status import PinStatus
from app.domain.value_objects.session_stage import SessionStage, SessionStatus
print('Domain layer imports OK')
" 2>/dev/null; then
        success "Camada de domínio - imports OK"
    else
        error "Camada de domínio - falha nos imports"
    fi
    
    log "Verificando imports da camada de aplicação..."
    if PYTHONPATH=backend python3 -c "
from app.application.use_cases.prompts.create_prompt import CreatePromptUseCase
from app.application.use_cases.prompts.get_prompt import GetPromptUseCase
from app.application.use_cases.prompts.list_prompts import ListPromptsUseCase
from app.application.use_cases.prompts.update_prompt_status import UpdatePromptStatusUseCase
from app.application.use_cases.pins.create_pin import CreatePinUseCase
from app.application.use_cases.pins.get_pins_by_prompt import GetPinsByPromptUseCase
from app.application.use_cases.pins.get_pin_stats import GetPinStatsUseCase
from app.application.use_cases.pipeline.start_pipeline import StartPipelineUseCase
print('Application layer imports OK')
" 2>/dev/null; then
        success "Camada de aplicação - imports OK"
    else
        error "Camada de aplicação - falha nos imports"
    fi
    
    log "Verificando imports da camada de infraestrutura..."
    if (cd backend && source .venv/bin/activate && python3 -c "
from app.infrastructure.database.mongodb.prompt_repository import MongoPromptRepository
from app.infrastructure.database.mongodb.pin_repository import MongoPinRepository
from app.infrastructure.database.mongodb.session_repository import MongoSessionRepository
from app.infrastructure.external_services.pinterest.warmup_service import PinterestWarmupService
from app.infrastructure.external_services.pinterest.scraping_service import PinterestScrapingService
from app.infrastructure.external_services.ai.ai_models_service import AIModelsService
from app.infrastructure.task_queue.celery_task_queue import CeleryTaskQueue
from app.infrastructure.websocket.websocket_manager import WebSocketManager
print('Infrastructure layer imports OK')
") 2>/dev/null; then
        success "Camada de infraestrutura - imports OK"
    else
        error "Camada de infraestrutura - falha nos imports"
    fi
    
    log "Verificando imports da camada de apresentação..."
    if (cd backend && source .venv/bin/activate && python3 -c "
from app.presentation.container import Container
from app.presentation.dependencies import get_create_prompt_use_case
print('Presentation layer imports OK')
") 2>/dev/null; then
        success "Camada de apresentação - imports OK"
    else
        error "Camada de apresentação - falha nos imports"
    fi
    
    success "Todos os imports Python verificados"
}

# Função para verificar dependências entre camadas
check_layer_dependencies() {
    section "Verificando dependências entre camadas..."
    
    log "Verificando se domínio não depende de outras camadas..."
    if PYTHONPATH=backend python3 -c "

# Verificar se entidades de domínio não importam de outras camadas
try:
    from app.domain.entities.prompt import Prompt
    from app.domain.entities.pin import Pin
    from app.domain.entities.session import Session
    
    # Verificar se não há imports de outras camadas
    import inspect
    prompt_source = inspect.getsource(Prompt)
    pin_source = inspect.getsource(Pin)
    session_source = inspect.getsource(Session)
    
    forbidden_imports = ['app.application', 'app.infrastructure', 'app.presentation']
    
    for source in [prompt_source, pin_source, session_source]:
        for forbidden in forbidden_imports:
            if forbidden in source:
                print(f'ERROR: Domain layer importing from {forbidden}')
                exit(1)
    
    print('Domain layer dependencies OK')
except Exception as e:
    print(f'ERROR: {e}')
    exit(1)
" 2>/dev/null; then
        success "Dependências da camada de domínio OK"
    else
        error "Camada de domínio tem dependências incorretas"
    fi
    
    log "Verificando se aplicação depende apenas de domínio..."
    if PYTHONPATH=backend python3 -c "

# Verificar se use cases dependem apenas de domínio e interfaces
try:
    from app.application.use_cases.prompts.create_prompt import CreatePromptUseCase
    
    import inspect
    source = inspect.getsource(CreatePromptUseCase)
    
    # Verificar se não há imports diretos de infraestrutura
    forbidden_imports = ['app.infrastructure.database', 'app.infrastructure.external_services']
    
    for forbidden in forbidden_imports:
        if forbidden in source:
            print(f'ERROR: Application layer importing from {forbidden}')
            exit(1)
    
    print('Application layer dependencies OK')
except Exception as e:
    print(f'ERROR: {e}')
    exit(1)
" 2>/dev/null; then
        success "Dependências da camada de aplicação OK"
    else
        error "Camada de aplicação tem dependências incorretas"
    fi
    
    success "Dependências entre camadas verificadas"
}

# Função para verificar injeção de dependências
check_dependency_injection() {
    section "Verificando injeção de dependências..."
    
    log "Verificando container de dependências..."
    if (cd backend && source .venv/bin/activate && python3 -c "
try:
    from app.presentation.container import Container
    
    # Verificar se o container tem todos os providers necessários
    container = Container()
    
    required_providers = [
        'prompt_repository',
        'pin_repository',
        'session_repository',
        'warmup_service',
        'scraping_service',
        'ai_models_service',
        'task_queue',
        'websocket_manager',
        'pipeline_service',
        'validation_service',
        'create_prompt_use_case',
        'get_prompt_use_case',
        'list_prompts_use_case',
        'update_prompt_status_use_case',
        'create_pin_use_case',
        'get_pins_by_prompt_use_case',
        'get_pin_stats_use_case',
        'start_pipeline_use_case'
    ]
    
    for provider in required_providers:
        if not hasattr(container, provider):
            print(f'ERROR: Missing provider: {provider}')
            exit(1)
    
    print('Dependency injection container OK')
except Exception as e:
    print(f'ERROR: {e}')
    exit(1)
") 2>/dev/null; then
        success "Container de injeção de dependências OK"
    else
        error "Falha no container de injeção de dependências"
    fi
    
    success "Injeção de dependências verificada"
}

# Função para verificar testes
check_tests() {
    section "Verificando estrutura de testes..."
    
    local test_dirs=(
        "backend/tests/domain"
        "backend/tests/application"
        "backend/tests/infrastructure"
        "backend/tests/presentation"
        "backend/tests/integration"
    )
    
    for test_dir in "${test_dirs[@]}"; do
        if [ -d "$test_dir" ]; then
            local test_files=$(find "$test_dir" -name "test_*.py" | wc -l)
            if [ "$test_files" -gt 0 ]; then
                success "✓ $test_dir ($test_files arquivos de teste)"
            else
                warning "⚠ $test_dir (sem arquivos de teste)"
            fi
        else
            error "✗ $test_dir não encontrado"
        fi
    done
    
    success "Estrutura de testes verificada"
}

# Função para verificar configurações
check_configurations() {
    section "Verificando configurações..."
    
    local config_files=(
        "backend/requirements.txt"
        "backend/Dockerfile"
        "backend/Dockerfile.worker"
        "docker-compose.dev.yml"
        "docker-compose.yml"
        "docker-compose.test.yml"
        "env.example"
    )
    
    for config_file in "${config_files[@]}"; do
        if [ -f "$config_file" ]; then
            success "✓ $config_file"
        else
            error "✗ $config_file não encontrado"
        fi
    done
    
    success "Configurações verificadas"
}

# Função para verificar scripts
check_scripts() {
    section "Verificando scripts..."
    
    local scripts=(
        "scripts/deploy-clean-arch.sh"
        "scripts/run-tests-clean-arch.sh"
        "scripts/validate-clean-arch.sh"
        "scripts/check-integrity.sh"
    )
    
    for script in "${scripts[@]}"; do
        if [ -f "$script" ]; then
            if [ -x "$script" ]; then
                success "✓ $script (executável)"
            else
                warning "⚠ $script (não executável)"
            fi
        else
            error "✗ $script não encontrado"
        fi
    done
    
    success "Scripts verificados"
}

# Função para verificar compatibilidade legada
check_legacy_compatibility() {
    section "Verificando compatibilidade legada..."
    
    log "Verificando módulo de compatibilidade..."
    if (cd backend && source .venv/bin/activate && python3 -c "
try:
    from app.legacy_compatibility import LegacyCompatibility, validate_migration, generate_migration_report
    
    # Verificar se a migração é válida
    if validate_migration():
        print('Migration validation OK')
    else:
        print('ERROR: Migration validation failed')
        exit(1)
    
    # Gerar relatório
    report = generate_migration_report()
    print(f'Migration report: {report[\"migration_status\"]}')
    
except Exception as e:
    print(f'ERROR: {e}')
    exit(1)
") 2>/dev/null; then
        success "Compatibilidade legada OK"
    else
        error "Falha na compatibilidade legada"
    fi
    
    success "Compatibilidade legada verificada"
}

# Função para gerar relatório de integridade
generate_integrity_report() {
    section "Gerando relatório de integridade..."
    
    local report_file="clean-arch-integrity-report.txt"
    
    cat > "$report_file" << EOF
# Relatório de Integridade - Clean Architecture
Gerado em: $(date)

## Estrutura de Diretórios
EOF
    
    echo "backend/app/domain/" >> "$report_file"
    find backend/app/domain -type f -name "*.py" | head -10 >> "$report_file"
    echo "" >> "$report_file"
    
    echo "backend/app/application/" >> "$report_file"
    find backend/app/application -type f -name "*.py" | head -10 >> "$report_file"
    echo "" >> "$report_file"
    
    echo "backend/app/infrastructure/" >> "$report_file"
    find backend/app/infrastructure -type f -name "*.py" | head -10 >> "$report_file"
    echo "" >> "$report_file"
    
    echo "backend/app/presentation/" >> "$report_file"
    find backend/app/presentation -type f -name "*.py" | head -10 >> "$report_file"
    echo "" >> "$report_file"
    
    echo "backend/tests/" >> "$report_file"
    find backend/tests -type f -name "test_*.py" | head -10 >> "$report_file"
    echo "" >> "$report_file"
    
    cat >> "$report_file" << EOF

## Configurações Docker
- docker-compose.dev.yml: $(if [ -f "docker-compose.dev.yml" ]; then echo "✓"; else echo "✗"; fi)
- docker-compose.yml: $(if [ -f "docker-compose.yml" ]; then echo "✓"; else echo "✗"; fi)
- docker-compose.test.yml: $(if [ -f "docker-compose.test.yml" ]; then echo "✓"; else echo "✗"; fi)

## Scripts
- deploy-clean-arch.sh: $(if [ -f "scripts/deploy-clean-arch.sh" ]; then echo "✓"; else echo "✗"; fi)
- run-tests-clean-arch.sh: $(if [ -f "scripts/run-tests-clean-arch.sh" ]; then echo "✓"; else echo "✗"; fi)
- validate-clean-arch.sh: $(if [ -f "scripts/validate-clean-arch.sh" ]; then echo "✓"; else echo "✗"; fi)
- check-integrity.sh: $(if [ -f "scripts/check-integrity.sh" ]; then echo "✓"; else echo "✗"; fi)

## Status da Migração
EOF
    
    # Adicionar status da migração
    if (cd backend && source .venv/bin/activate && python3 -c "
from app.legacy_compatibility import generate_migration_report
report = generate_migration_report()
print(f'Status: {report[\"migration_status\"]}')
print(f'Total files: {report[\"total_files\"]}')
print(f'Files with legacy imports: {report[\"files_with_legacy_imports\"]}')
") >> "$report_file" 2>/dev/null; then
        success "Relatório gerado: $report_file"
    else
        warning "Falha ao gerar status da migração no relatório"
    fi
}

# Função principal
main() {
    log "Iniciando verificação de integridade da Clean Architecture..."
    
    check_python_imports
    check_layer_dependencies
    check_dependency_injection
    check_tests
    check_configurations
    check_scripts
    check_legacy_compatibility
    generate_integrity_report
    
    success "Verificação de integridade concluída com sucesso! 🎉"
    
    echo ""
    info "Resumo da verificação:"
    echo "  ✅ Imports Python - OK"
    echo "  ✅ Dependências entre camadas - OK"
    echo "  ✅ Injeção de dependências - OK"
    echo "  ✅ Estrutura de testes - OK"
    echo "  ✅ Configurações - OK"
    echo "  ✅ Scripts - OK"
    echo "  ✅ Compatibilidade legada - OK"
    
    echo ""
    info "Relatório de integridade salvo em: clean-arch-integrity-report.txt"
}

# Verificar argumentos
case "${1:-}" in
    "imports")
        check_python_imports
        ;;
    "dependencies")
        check_layer_dependencies
        ;;
    "di")
        check_dependency_injection
        ;;
    "tests")
        check_tests
        ;;
    "config")
        check_configurations
        ;;
    "scripts")
        check_scripts
        ;;
    "legacy")
        check_legacy_compatibility
        ;;
    "report")
        generate_integrity_report
        ;;
    "help"|"-h"|"--help")
        echo "Uso: $0 [comando]"
        echo ""
        echo "Comandos disponíveis:"
        echo "  (sem comando) - Executa verificação completa"
        echo "  imports       - Verifica apenas imports Python"
        echo "  dependencies  - Verifica apenas dependências entre camadas"
        echo "  di            - Verifica apenas injeção de dependências"
        echo "  tests         - Verifica apenas estrutura de testes"
        echo "  config        - Verifica apenas configurações"
        echo "  scripts       - Verifica apenas scripts"
        echo "  legacy        - Verifica apenas compatibilidade legada"
        echo "  report        - Gera apenas relatório de integridade"
        echo "  help          - Mostra esta ajuda"
        ;;
    *)
        main
        ;;
esac
