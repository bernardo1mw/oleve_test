#!/bin/bash

# Script de entrada personalizado para MongoDB com Replica Set
# Este script garante que o replica set seja inicializado corretamente

echo "🚀 Iniciando MongoDB com Replica Set..."

# Iniciar MongoDB em background
mongod --bind_ip_all --replSet rs0 &
MONGO_PID=$!

# Aguardar MongoDB estar pronto
echo "⏳ Aguardando MongoDB estar pronto..."
sleep 10

# Executar script de inicialização do replica set
echo "🔄 Executando inicialização do Replica Set..."
/docker-entrypoint-initdb.d/mongo-replica-init.sh

# Aguardar replica set estar pronto
echo "⏳ Aguardando Replica Set estar pronto..."
sleep 10

# Executar script de inicialização do banco
echo "📊 Executando inicialização do banco de dados..."
mongosh --quiet --file /docker-entrypoint-initdb.d/mongo-init.js

echo "✅ MongoDB com Replica Set inicializado com sucesso!"

# Manter o processo MongoDB rodando
wait $MONGO_PID
