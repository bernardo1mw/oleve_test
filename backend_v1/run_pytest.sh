#!/bin/bash

# Script para executar testes com pytest
echo "🚀 Executando testes com pytest - Oleve AI System"
echo "=================================================="

# Verifica se estamos no diretório correto
if [ ! -f "requirements.txt" ]; then
    echo "❌ Execute este script no diretório backend/"
    exit 1
fi

# Verifica se o ambiente virtual está ativo
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Ambiente virtual não detectado. Recomendado ativar antes de executar."
fi

echo ""
echo "📋 Opções de teste:"
echo "1. Todos os testes"
echo "2. Testes unitários apenas"
echo "3. Testes de integração apenas"
echo "4. Testes com cobertura"
echo "5. Testes específicos por marcador"
echo "6. Testes rápidos (sem testes lentos)"
echo ""

read -p "Escolha a opção (1-6): " choice

case $choice in
    1)
        echo "🎯 Executando todos os testes..."
        pytest tests/ -v
        ;;
    2)
        echo "🔧 Executando testes unitários..."
        pytest tests/ -v -m "unit"
        ;;
    3)
        echo "🔗 Executando testes de integração..."
        pytest tests/ -v -m "integration"
        ;;
    4)
        echo "📊 Executando testes com cobertura..."
        pytest tests/ -v --cov=app --cov-report=html --cov-report=term
        ;;
    5)
        echo "🏷️  Marcadores disponíveis:"
        echo "  - unit: Testes unitários"
        echo "  - integration: Testes de integração"
        echo "  - slow: Testes lentos"
        echo "  - ai: Testes de modelos de IA"
        echo "  - database: Testes de banco de dados"
        echo "  - mock: Testes com mocks"
        echo ""
        read -p "Digite o marcador (ex: unit, integration, ai): " marker
        pytest tests/ -v -m "$marker"
        ;;
    6)
        echo "⚡ Executando testes rápidos..."
        pytest tests/ -v -m "not slow"
        ;;
    *)
        echo "❌ Opção inválida"
        exit 1
        ;;
esac

echo ""
echo "✅ Testes concluídos!"
