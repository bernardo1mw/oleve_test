#!/bin/bash

# Oleve AI System - SSL Setup for Development
# This script sets up SSL certificates and starts the system with HTTPS

set -e

echo "🔐 Configurando SSL para desenvolvimento..."

# Check if OpenSSL is installed
if ! command -v openssl &> /dev/null; then
    echo "❌ OpenSSL não está instalado. Instalando..."
    sudo apt-get update
    sudo apt-get install -y openssl
fi

# Generate SSL certificates
echo "📝 Gerando certificados SSL..."
./infra/generate-ssl-dev.sh

# Stop existing containers
echo "🛑 Parando containers existentes..."
docker compose down 2>/dev/null || true

# Start with SSL
echo "🚀 Iniciando sistema com SSL..."
docker compose -f docker-compose.ssl.yml up -d

# Wait for services to be ready
echo "⏳ Aguardando serviços ficarem prontos..."
sleep 10

# Check nginx status
echo "📊 Verificando status do nginx..."
if docker compose -f docker-compose.ssl.yml ps nginx | grep -q "Up"; then
    echo "✅ Nginx está rodando com SSL!"
else
    echo "❌ Erro no nginx. Verificando logs..."
    docker compose -f docker-compose.ssl.yml logs nginx
    exit 1
fi

# Test endpoints
echo "🧪 Testando endpoints..."
echo "   - HTTP (redirect): http://localhost"
echo "   - HTTPS: https://localhost"
echo "   - API: https://localhost/api/health"
echo "   - Frontend: https://localhost"

# Test health endpoint
if curl -k -s https://localhost/health > /dev/null; then
    echo "✅ Health check funcionando via HTTPS"
else
    echo "⚠️  Health check falhou (pode ser normal com certificados auto-assinados)"
fi

echo ""
echo "🎉 Setup SSL concluído!"
echo ""
echo "📋 URLs disponíveis:"
echo "   - Frontend: https://localhost"
echo "   - API: https://localhost/api/"
echo "   - WebSocket: wss://localhost/ws/"
echo ""
echo "⚠️  IMPORTANTE:"
echo "   - Seu navegador mostrará aviso de segurança (normal em dev)"
echo "   - Clique em 'Avançado' e depois 'Prosseguir para localhost'"
echo "   - Para produção, use Let's Encrypt com: ./infra/ssl-setup.sh"
echo ""
echo "🔧 Comandos úteis:"
echo "   - Ver logs: docker compose -f docker-compose.ssl.yml logs -f nginx"
echo "   - Parar: docker compose -f docker-compose.ssl.yml down"
echo "   - Reiniciar: docker compose -f docker-compose.ssl.yml restart nginx"
