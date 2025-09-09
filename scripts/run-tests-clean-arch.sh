#!/bin/bash

# Script para executar testes da Clean Architecture
# Atualizado para funcionar com a nova estrutura

set -e

echo "🧪 Executando testes da Clean Architecture..."

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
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

# Verificar se estamos no diretório correto
if [ ! -f "docker-compose.dev.yml" ]; then
    error "Execute este script a partir do diretório raiz do projeto"
fi

# Função para verificar dependências
check_dependencies() {
    log "Verificando dependências..."
    
    if ! command -v docker &> /dev/null; then
        error "Docker não está instalado"
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose não está instalado"
    fi
    
    success "Dependências verificadas"
}

# Função para configurar ambiente de teste
setup_test_environment() {
    log "Configurando ambiente de teste..."
    
    # Criar .env.test se não existir
    if [ ! -f ".env.test" ]; then
        log "Criando .env.test..."
        cp env.example .env.test
        sed -i 's/ENVIRONMENT=development/ENVIRONMENT=test/' .env.test
        sed -i 's/MONGODB_DATABASE=oleve/MONGODB_DATABASE=oleve_test/' .env.test
        sed -i 's/DEBUG=true/DEBUG=false/' .env.test
        sed -i 's/LOG_LEVEL=INFO/LOG_LEVEL=WARNING/' .env.test
    fi
    
    success "Ambiente de teste configurado"
}

# Função para executar testes unitários
run_unit_tests() {
    log "Executando testes unitários..."
    
    docker-compose -f docker-compose.dev.yml run --rm api \
        python -m pytest tests/domain/ tests/application/ tests/infrastructure/ \
        -v --tb=short --cov=app --cov-report=term-missing --cov-report=html
    
    success "Testes unitários concluídos"
}

# Função para executar testes de integração
run_integration_tests() {
    log "Executando testes de integração..."
    
    # Iniciar serviços de teste
    log "Iniciando serviços de teste..."
    docker-compose -f docker-compose.dev.yml up -d mongodb redis
    
    # Aguardar serviços estarem prontos
    log "Aguardando serviços estarem prontos..."
    sleep 15
    
    # Executar testes de integração
    docker-compose -f docker-compose.dev.yml run --rm api \
        python -m pytest tests/integration/ tests/presentation/ \
        -v --tb=short
    
    # Parar serviços de teste
    log "Parando serviços de teste..."
    docker-compose -f docker-compose.dev.yml down
    
    success "Testes de integração concluídos"
}

# Função para executar todos os testes
run_all_tests() {
    log "Executando todos os testes..."
    
    # Iniciar serviços de teste
    log "Iniciando serviços de teste..."
    docker-compose -f docker-compose.dev.yml up -d mongodb redis
    
    # Aguardar serviços estarem prontos
    log "Aguardando serviços estarem prontos..."
    sleep 15
    
    # Executar todos os testes
    docker-compose -f docker-compose.dev.yml run --rm api \
        python -m pytest tests/ \
        -v --tb=short --cov=app --cov-report=term-missing --cov-report=html \
        --cov-report=xml
    
    # Parar serviços de teste
    log "Parando serviços de teste..."
    docker-compose -f docker-compose.dev.yml down
    
    success "Todos os testes concluídos"
}

# Função para executar testes com coverage
run_tests_with_coverage() {
    log "Executando testes com coverage..."
    
    # Iniciar serviços de teste
    log "Iniciando serviços de teste..."
    docker-compose -f docker-compose.dev.yml up -d mongodb redis
    
    # Aguardar serviços estarem prontos
    log "Aguardando serviços estarem prontos..."
    sleep 15
    
    # Executar testes com coverage
    docker-compose -f docker-compose.dev.yml run --rm api \
        python -m pytest tests/ \
        --cov=app \
        --cov-report=term-missing \
        --cov-report=html \
        --cov-report=xml \
        --cov-fail-under=80 \
        -v
    
    # Parar serviços de teste
    log "Parando serviços de teste..."
    docker-compose -f docker-compose.dev.yml down
    
    success "Testes com coverage concluídos"
}

# Função para executar testes específicos
run_specific_tests() {
    local test_path="$1"
    
    if [ -z "$test_path" ]; then
        error "Especifique o caminho dos testes (ex: tests/domain/test_entities.py)"
    fi
    
    log "Executando testes específicos: $test_path"
    
    # Iniciar serviços de teste se necessário
    if [[ "$test_path" == *"integration"* ]] || [[ "$test_path" == *"presentation"* ]]; then
        log "Iniciando serviços de teste..."
        docker-compose -f docker-compose.dev.yml up -d mongodb redis
        sleep 15
    fi
    
    # Executar testes específicos
    docker-compose -f docker-compose.dev.yml run --rm api \
        python -m pytest "$test_path" -v --tb=short
    
    # Parar serviços de teste se foram iniciados
    if [[ "$test_path" == *"integration"* ]] || [[ "$test_path" == *"presentation"* ]]; then
        log "Parando serviços de teste..."
        docker-compose -f docker-compose.dev.yml down
    fi
    
    success "Testes específicos concluídos"
}

# Função para mostrar relatório de coverage
show_coverage_report() {
    log "Mostrando relatório de coverage..."
    
    if [ -f "backend/htmlcov/index.html" ]; then
        log "Relatório HTML disponível em: backend/htmlcov/index.html"
        log "Abra no navegador para visualizar o relatório completo"
    else
        warning "Relatório de coverage não encontrado. Execute os testes primeiro."
    fi
}

# Função para limpar arquivos de teste
cleanup() {
    log "Limpando arquivos de teste..."
    
    # Remover arquivos de coverage
    rm -rf backend/htmlcov/
    rm -f backend/coverage.xml
    rm -f backend/.coverage
    
    # Parar serviços de teste se estiverem rodando
    docker-compose -f docker-compose.dev.yml down --remove-orphans
    
    success "Limpeza concluída"
}

# Função principal
main() {
    log "Iniciando execução de testes da Clean Architecture..."
    
    check_dependencies
    setup_test_environment
    
    case "${1:-all}" in
        "unit")
            run_unit_tests
            ;;
        "integration")
            run_integration_tests
            ;;
        "coverage")
            run_tests_with_coverage
            show_coverage_report
            ;;
        "specific")
            run_specific_tests "$2"
            ;;
        "cleanup")
            cleanup
            ;;
        "all"|*)
            run_all_tests
            show_coverage_report
            ;;
    esac
    
    success "Execução de testes concluída! 🎉"
}

# Verificar argumentos
case "${1:-}" in
    "help"|"-h"|"--help")
        echo "Uso: $0 [comando] [argumentos]"
        echo ""
        echo "Comandos disponíveis:"
        echo "  all        - Executa todos os testes (padrão)"
        echo "  unit       - Executa apenas testes unitários"
        echo "  integration - Executa apenas testes de integração"
        echo "  coverage   - Executa testes com relatório de coverage"
        echo "  specific   - Executa testes específicos (ex: tests/domain/test_entities.py)"
        echo "  cleanup    - Limpa arquivos de teste"
        echo "  help       - Mostra esta ajuda"
        echo ""
        echo "Exemplos:"
        echo "  $0                                    # Executa todos os testes"
        echo "  $0 unit                              # Executa apenas testes unitários"
        echo "  $0 coverage                          # Executa com coverage"
        echo "  $0 specific tests/domain/test_entities.py  # Executa teste específico"
        ;;
    *)
        main "$@"
        ;;
esac
