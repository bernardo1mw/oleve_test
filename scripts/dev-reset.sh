#!/bin/bash

echo "🔄 Resetando ambiente de desenvolvimento com Replica Set..."

# Parar todos os containers
echo "📦 Parando containers..."
docker compose -f docker-compose.dev.yml down

# Remover volumes do MongoDB para limpar dados
echo "🗑️ Removendo volumes do MongoDB..."
docker volume rm oleve_mongodb_data oleve_mongodb_config 2>/dev/null || true

# Remover volumes do Redis
echo "🗑️ Removendo volumes do Redis..."
docker volume rm oleve_redis_data 2>/dev/null || true

# Limpar containers e imagens não utilizadas
echo "🧹 Limpando containers e imagens não utilizadas..."
docker system prune -f

# Reconstruir e iniciar containers
echo "🚀 Reconstruindo e iniciando containers..."
docker compose -f docker-compose.dev.yml up --build -d

# Aguardar MongoDB estar pronto (agora com inicialização automática)
echo "⏳ Aguardando MongoDB com Replica Set estar pronto..."
sleep 45

# Verificar status dos containers
echo "📊 Status dos containers:"
docker compose -f docker-compose.dev.yml ps

echo "✅ Ambiente de desenvolvimento com Replica Set resetado com sucesso!"
echo ""
echo "🌐 URLs de acesso:"
echo "   - Frontend: http://localhost:3000"
echo "   - API: http://localhost:8000"
echo "   - API Docs: http://localhost:8000/docs"
echo "   - MongoDB: localhost:27017 (Replica Set: rs0)"
echo "   - Redis: localhost:6379"
echo ""
echo "📝 Logs em tempo real:"
echo "   docker compose -f docker-compose.dev.yml logs -f"
echo ""
echo "🔍 Verificar status do MongoDB:"
echo "   ./scripts/check-mongodb.sh"
echo ""
echo "🧪 Testar configuração completa:"
echo "   ./scripts/test-mongodb-setup.sh"
