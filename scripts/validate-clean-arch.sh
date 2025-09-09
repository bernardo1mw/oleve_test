#!/bin/bash

# Script de validação completa da Clean Architecture
# Testa todos os componentes e fluxos do sistema

set -e

echo "🔍 Validando sistema Clean Architecture..."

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

# Função para verificar dependências
check_dependencies() {
    section "Verificando dependências do sistema..."
    
    if ! command -v docker &> /dev/null; then
        error "Docker não está instalado"
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose não está instalado"
    fi
    
    if ! command -v curl &> /dev/null; then
        error "curl não está instalado"
    fi
    
    if ! command -v jq &> /dev/null; then
        warning "jq não está instalado (recomendado para validação JSON)"
    fi
    
    success "Dependências verificadas"
}

# Função para verificar arquivos de configuração
check_configuration_files() {
    section "Verificando arquivos de configuração..."
    
    local files=(
        ".env"
        "docker-compose.dev.yml"
        "docker-compose.yml"
        "docker-compose.test.yml"
        "backend/requirements.txt"
        "backend/Dockerfile"
        "backend/Dockerfile.worker"
        "env.example"
    )
    
    for file in "${files[@]}"; do
        if [ -f "$file" ]; then
            success "✓ $file"
        else
            error "✗ $file não encontrado"
        fi
    done
    
    success "Arquivos de configuração verificados"
}

# Função para verificar estrutura de diretórios
check_directory_structure() {
    section "Verificando estrutura de diretórios..."
    
    local dirs=(
        "backend/app/domain"
        "backend/app/application"
        "backend/app/infrastructure"
        "backend/app/presentation"
        "backend/app/shared"
        "backend/tests/domain"
        "backend/tests/application"
        "backend/tests/infrastructure"
        "backend/tests/presentation"
        "backend/tests/integration"
        "frontend/src"
        "infra"
        "scripts"
    )
    
    for dir in "${dirs[@]}"; do
        if [ -d "$dir" ]; then
            success "✓ $dir"
        else
            error "✗ $dir não encontrado"
        fi
    done
    
    success "Estrutura de diretórios verificada"
}

# Função para verificar arquivos Python
check_python_files() {
    section "Verificando arquivos Python..."
    
    local python_files=(
        "backend/app/domain/entities/prompt.py"
        "backend/app/domain/entities/pin.py"
        "backend/app/domain/entities/session.py"
        "backend/app/application/use_cases/prompts/create_prompt.py"
        "backend/app/infrastructure/database/mongodb/prompt_repository.py"
        "backend/app/presentation/controllers/prompts_controller.py"
        "backend/app/presentation/container.py"
        "backend/app/infrastructure/workers/celery_worker.py"
    )
    
    for file in "${python_files[@]}"; do
        if [ -f "$file" ]; then
            success "✓ $file"
        else
            error "✗ $file não encontrado"
        fi
    done
    
    success "Arquivos Python verificados"
}

# Função para verificar sintaxe Python
check_python_syntax() {
    section "Verificando sintaxe Python..."
    
    log "Verificando sintaxe dos arquivos Python..."
    
    # Verificar sintaxe dos arquivos principais
    local python_files=(
        "backend/app/domain/entities/prompt.py"
        "backend/app/domain/entities/pin.py"
        "backend/app/domain/entities/session.py"
        "backend/app/application/use_cases/prompts/create_prompt.py"
        "backend/app/infrastructure/database/mongodb/prompt_repository.py"
        "backend/app/presentation/controllers/prompts_controller.py"
        "backend/app/presentation/container.py"
    )
    
    for file in "${python_files[@]}"; do
        if python3 -m py_compile "$file" 2>/dev/null; then
            success "✓ $file (sintaxe OK)"
        else
            error "✗ $file (erro de sintaxe)"
        fi
    done
    
    success "Sintaxe Python verificada"
}

# Função para construir imagens Docker
build_docker_images() {
    section "Construindo imagens Docker..."
    
    log "Construindo imagem da API..."
    if docker-compose -f docker-compose.dev.yml build api; then
        success "Imagem da API construída"
    else
        error "Falha ao construir imagem da API"
    fi
    
    log "Construindo imagem do Worker..."
    if docker-compose -f docker-compose.dev.yml build worker; then
        success "Imagem do Worker construída"
    else
        error "Falha ao construir imagem do Worker"
    fi
    
    log "Construindo imagem do Frontend..."
    if docker-compose -f docker-compose.dev.yml build frontend; then
        success "Imagem do Frontend construída"
    else
        error "Falha ao construir imagem do Frontend"
    fi
    
    success "Todas as imagens construídas"
}

# Função para iniciar serviços
start_services() {
    section "Iniciando serviços..."
    
    log "Parando serviços existentes..."
    docker-compose -f docker-compose.dev.yml down --remove-orphans
    
    log "Iniciando MongoDB..."
    docker-compose -f docker-compose.dev.yml up -d mongodb
    
    log "Aguardando MongoDB estar pronto..."
    sleep 20
    
    log "Iniciando Redis..."
    docker-compose -f docker-compose.dev.yml up -d redis
    
    log "Aguardando Redis estar pronto..."
    sleep 10
    
    log "Iniciando API..."
    docker-compose -f docker-compose.dev.yml up -d api
    
    log "Aguardando API estar pronta..."
    sleep 30
    
    log "Iniciando Worker..."
    docker-compose -f docker-compose.dev.yml up -d worker
    
    log "Aguardando Worker estar pronto..."
    sleep 20
    
    log "Iniciando Frontend..."
    docker-compose -f docker-compose.dev.yml up -d frontend
    
    log "Aguardando Frontend estar pronto..."
    sleep 15
    
    log "Iniciando Nginx..."
    docker-compose -f docker-compose.dev.yml up -d nginx
    
    success "Todos os serviços iniciados"
}

# Função para verificar saúde dos serviços
check_services_health() {
    section "Verificando saúde dos serviços..."
    
    # Verificar MongoDB
    log "Verificando MongoDB..."
    if docker-compose -f docker-compose.dev.yml exec -T mongodb mongosh --eval "db.adminCommand('ping')" &> /dev/null; then
        success "MongoDB está saudável"
    else
        error "MongoDB não está respondendo"
    fi
    
    # Verificar Redis
    log "Verificando Redis..."
    if docker-compose -f docker-compose.dev.yml exec -T redis redis-cli ping &> /dev/null; then
        success "Redis está saudável"
    else
        error "Redis não está respondendo"
    fi
    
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
    if docker-compose -f docker-compose.dev.yml exec -T worker celery -A app.infrastructure.workers.celery_worker inspect ping &> /dev/null; then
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
    
    success "Verificação de saúde concluída"
}

# Função para testar endpoints da API
test_api_endpoints() {
    section "Testando endpoints da API..."
    
    local base_url="http://localhost:8000"
    
    # Testar health check
    log "Testando health check..."
    if curl -f "$base_url/health" &> /dev/null; then
        success "Health check OK"
    else
        error "Health check falhou"
    fi
    
    # Testar docs
    log "Testando documentação..."
    if curl -f "$base_url/docs" &> /dev/null; then
        success "Documentação acessível"
    else
        warning "Documentação pode não estar acessível"
    fi
    
    # Testar endpoint de prompts
    log "Testando endpoint de prompts..."
    if curl -f "$base_url/api/v1/prompts/" &> /dev/null; then
        success "Endpoint de prompts acessível"
    else
        error "Endpoint de prompts não acessível"
    fi
    
    # Testar endpoint de pins
    log "Testando endpoint de pins..."
    if curl -f "$base_url/api/v1/pins/" &> /dev/null; then
        success "Endpoint de pins acessível"
    else
        error "Endpoint de pins não acessível"
    fi
    
    # Testar endpoint de pipeline
    log "Testando endpoint de pipeline..."
    if curl -f "$base_url/api/v1/pipeline/health" &> /dev/null; then
        success "Endpoint de pipeline acessível"
    else
        error "Endpoint de pipeline não acessível"
    fi
    
    success "Testes de endpoints concluídos"
}

# Função para testar funcionalidade completa
test_full_functionality() {
    section "Testando funcionalidade completa..."
    
    local base_url="http://localhost:8000"
    
    # Criar um prompt de teste
    log "Criando prompt de teste..."
    local prompt_response=$(curl -s -X POST "$base_url/api/v1/prompts/" \
        -H "Content-Type: application/json" \
        -d '{
            "text": "test prompt for validation",
            "warmup_mode": "full"
        }')
    
    if [ $? -eq 0 ]; then
        success "Prompt criado com sucesso"
        
        # Extrair ID do prompt (se jq estiver disponível)
        if command -v jq &> /dev/null; then
            local prompt_id=$(echo "$prompt_response" | jq -r '.id')
            if [ "$prompt_id" != "null" ] && [ "$prompt_id" != "" ]; then
                info "ID do prompt: $prompt_id"
                
                # Testar obtenção do prompt
                log "Testando obtenção do prompt..."
                if curl -f "$base_url/api/v1/prompts/$prompt_id" &> /dev/null; then
                    success "Prompt obtido com sucesso"
                else
                    warning "Falha ao obter prompt"
                fi
                
                # Testar listagem de prompts
                log "Testando listagem de prompts..."
                if curl -f "$base_url/api/v1/prompts/" &> /dev/null; then
                    success "Listagem de prompts OK"
                else
                    warning "Falha na listagem de prompts"
                fi
            fi
        fi
    else
        error "Falha ao criar prompt de teste"
    fi
    
    success "Teste de funcionalidade concluído"
}

# Função para verificar logs
check_logs() {
    section "Verificando logs dos serviços..."
    
    log "Logs da API:"
    docker-compose -f docker-compose.dev.yml logs --tail=10 api
    
    log "Logs do Worker:"
    docker-compose -f docker-compose.dev.yml logs --tail=10 worker
    
    log "Logs do MongoDB:"
    docker-compose -f docker-compose.dev.yml logs --tail=5 mongodb
    
    log "Logs do Redis:"
    docker-compose -f docker-compose.dev.yml logs --tail=5 redis
    
    success "Logs verificados"
}

# Função para mostrar status final
show_final_status() {
    section "Status final do sistema:"
    
    echo ""
    log "Status dos containers:"
    docker-compose -f docker-compose.dev.yml ps
    
    echo ""
    log "URLs disponíveis:"
    echo "  🌐 Frontend: http://localhost"
    echo "  🔧 API: http://localhost:8000"
    echo "  📚 API Docs: http://localhost:8000/docs"
    echo "  ❤️  Health Check: http://localhost:8000/health"
    echo "  📊 Metrics: http://localhost:8000/metrics"
    
    echo ""
    log "Comandos úteis:"
    echo "  📋 Ver logs: docker-compose -f docker-compose.dev.yml logs -f"
    echo "  🛑 Parar: docker-compose -f docker-compose.dev.yml down"
    echo "  🔄 Reiniciar: docker-compose -f docker-compose.dev.yml restart"
    echo "  🧪 Executar testes: ./scripts/run-tests-clean-arch.sh"
}

# Função para limpeza
cleanup() {
    section "Limpando recursos..."
    
    log "Parando todos os serviços..."
    docker-compose -f docker-compose.dev.yml down --remove-orphans
    
    log "Removendo volumes não utilizados..."
    docker volume prune -f
    
    success "Limpeza concluída"
}

# Função principal
main() {
    log "Iniciando validação completa da Clean Architecture..."
    
    check_dependencies
    check_configuration_files
    check_directory_structure
    check_python_files
    check_python_syntax
    build_docker_images
    start_services
    check_services_health
    test_api_endpoints
    test_full_functionality
    check_logs
    show_final_status
    
    success "Validação completa concluída com sucesso! 🎉"
    
    echo ""
    info "O sistema está funcionando corretamente com a nova arquitetura Clean Architecture!"
    info "Todos os componentes foram validados e estão operacionais."
}

# Verificar argumentos
case "${1:-}" in
    "cleanup")
        cleanup
        ;;
    "health")
        check_services_health
        ;;
    "endpoints")
        test_api_endpoints
        ;;
    "logs")
        check_logs
        ;;
    "status")
        show_final_status
        ;;
    "help"|"-h"|"--help")
        echo "Uso: $0 [comando]"
        echo ""
        echo "Comandos disponíveis:"
        echo "  (sem comando) - Executa validação completa"
        echo "  health        - Verifica apenas saúde dos serviços"
        echo "  endpoints     - Testa apenas endpoints da API"
        echo "  logs          - Mostra logs dos serviços"
        echo "  status        - Mostra status final"
        echo "  cleanup       - Limpa recursos"
        echo "  help          - Mostra esta ajuda"
        ;;
    *)
        main
        ;;
esac
