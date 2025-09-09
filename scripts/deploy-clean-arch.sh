#!/bin/bash

# Script de deploy para Clean Architecture
# Atualizado para funcionar com a nova estrutura

set -e

echo "🚀 Iniciando deploy da Clean Architecture..."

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
if [ ! -f "docker-compose.yml" ]; then
    error "Execute este script a partir do diretório raiz do projeto"
fi

# Verificar se .env existe
if [ ! -f ".env" ]; then
    warning ".env não encontrado, copiando de env.example"
    cp env.example .env
    warning "Por favor, configure as variáveis no arquivo .env antes de continuar"
    exit 1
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

# Função para build das imagens
build_images() {
    log "Construindo imagens Docker..."
    
    # Build da API
    log "Construindo imagem da API..."
    docker-compose build api
    
    # Build do Worker
    log "Construindo imagem do Worker..."
    docker-compose build worker
    
    # Build do Frontend
    log "Construindo imagem do Frontend..."
    docker-compose build frontend
    
    success "Imagens construídas com sucesso"
}

# Função para parar serviços existentes
stop_services() {
    log "Parando serviços existentes..."
    docker-compose down --remove-orphans
    success "Serviços parados"
}

# Função para iniciar serviços
start_services() {
    log "Iniciando serviços..."
    
    # Iniciar Redis primeiro
    log "Iniciando Redis..."
    docker-compose up -d redis
    
    # Aguardar Redis estar pronto
    log "Aguardando Redis estar pronto..."
    sleep 10
    
    # Iniciar API
    log "Iniciando API..."
    docker-compose up -d api
    
    # Aguardar API estar pronta
    log "Aguardando API estar pronta..."
    sleep 30
    
    # Iniciar Worker
    log "Iniciando Worker..."
    docker-compose up -d worker
    
    # Iniciar Frontend
    log "Iniciando Frontend..."
    docker-compose up -d frontend
    
    # Iniciar Nginx
    log "Iniciando Nginx..."
    docker-compose up -d nginx
    
    success "Serviços iniciados"
}

# Função para verificar saúde dos serviços
check_health() {
    log "Verificando saúde dos serviços..."
    
    # Verificar API
    log "Verificando API..."
    for i in {1..30}; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            success "API está saudável"
            break
        fi
        if [ $i -eq 30 ]; then
            error "API não está respondendo após 30 tentativas"
        fi
        sleep 2
    done
    
    # Verificar Worker
    log "Verificando Worker..."
    if docker-compose exec -T worker celery -A app.infrastructure.workers.celery_worker inspect ping &> /dev/null; then
        success "Worker está saudável"
    else
        warning "Worker pode não estar totalmente pronto ainda"
    fi
    
    # Verificar Frontend
    log "Verificando Frontend..."
    for i in {1..10}; do
        if curl -f http://localhost &> /dev/null; then
            success "Frontend está saudável"
            break
        fi
        if [ $i -eq 10 ]; then
            warning "Frontend pode não estar totalmente pronto ainda"
        fi
        sleep 2
    done
}

# Função para mostrar status
show_status() {
    log "Status dos serviços:"
    docker-compose ps
    
    echo ""
    log "URLs disponíveis:"
    echo "  🌐 Frontend: http://localhost"
    echo "  🔧 API: http://localhost:8000"
    echo "  📚 API Docs: http://localhost:8000/docs"
    echo "  ❤️  Health Check: http://localhost:8000/health"
    echo "  📊 Metrics: http://localhost:8000/metrics"
}

# Função para logs
show_logs() {
    log "Mostrando logs dos serviços..."
    docker-compose logs --tail=50
}

# Função principal
main() {
    log "Iniciando deploy da Clean Architecture..."
    
    check_dependencies
    stop_services
    build_images
    start_services
    check_health
    show_status
    
    success "Deploy concluído com sucesso! 🎉"
    
    echo ""
    log "Para ver logs em tempo real, execute:"
    echo "  docker-compose logs -f"
    
    echo ""
    log "Para parar os serviços, execute:"
    echo "  docker-compose down"
}

# Verificar argumentos
case "${1:-}" in
    "logs")
        show_logs
        ;;
    "status")
        show_status
        ;;
    "health")
        check_health
        ;;
    "stop")
        stop_services
        ;;
    "restart")
        stop_services
        start_services
        check_health
        show_status
        ;;
    *)
        main
        ;;
esac
