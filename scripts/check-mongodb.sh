#!/bin/bash

echo "🔍 Verificando status do MongoDB com Replica Set..."

# Verificar se o container está rodando
echo "📦 Status do container MongoDB:"
docker compose -f docker-compose.dev.yml ps mongodb

echo ""
echo "📋 Logs do MongoDB (últimas 20 linhas):"
docker compose -f docker-compose.dev.yml logs --tail=20 mongodb

echo ""
echo "🏥 Health check do MongoDB:"
docker compose -f docker-compose.dev.yml exec -T mongodb mongosh --quiet --eval "db.adminCommand('ping')" 2>/dev/null && echo "✅ MongoDB está respondendo" || echo "❌ MongoDB não está respondendo"

echo ""
echo "🔄 Status do Replica Set:"
docker compose -f docker-compose.dev.yml exec -T mongodb mongosh --quiet --eval "rs.status()" 2>/dev/null || echo "❌ Não foi possível verificar o status do replica set"

echo ""
echo "📊 Configuração do Replica Set:"
docker compose -f docker-compose.dev.yml exec -T mongodb mongosh --quiet --eval "rs.conf()" 2>/dev/null || echo "❌ Não foi possível verificar a configuração do replica set"

echo ""
echo "💾 Volumes do MongoDB:"
docker volume ls | grep mongodb

echo ""
echo "🔧 Para reiniciar apenas o MongoDB:"
echo "   docker compose -f docker-compose.dev.yml restart mongodb"
echo ""
echo "🔧 Para ver logs em tempo real:"
echo "   docker compose -f docker-compose.dev.yml logs -f mongodb"
echo ""
echo "🔧 Para conectar ao MongoDB:"
echo "   docker compose -f docker-compose.dev.yml exec mongodb mongosh"
