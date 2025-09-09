#!/bin/bash

# Script para inicializar o Replica Set do MongoDB
echo "Inicializando Replica Set do MongoDB..."

# Aguardar MongoDB estar pronto
until mongosh --eval "print('MongoDB está pronto')" > /dev/null 2>&1; do
    echo "Aguardando MongoDB estar pronto..."
    sleep 2
done

# Verificar se o Replica Set já está inicializado
if mongosh --eval "rs.status().ok" > /dev/null 2>&1; then
    echo "Replica Set já está inicializado"
else
    echo "Inicializando Replica Set..."
    mongosh --eval "
        rs.initiate({
            _id: 'rs0',
            members: [
                { _id: 0, host: 'mongodb:27017' }
            ]
        })
    "
    
    # Aguardar Replica Set estar pronto
    echo "Aguardando Replica Set estar pronto..."
    until mongosh --eval "rs.status().ok" > /dev/null 2>&1; do
        echo "Replica Set ainda não está pronto, aguardando..."
        sleep 5
    done
    echo "Replica Set inicializado com sucesso!"
fi
