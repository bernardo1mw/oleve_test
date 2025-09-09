#!/bin/bash

# Script para executar todos os testes da FASE 2
echo "🚀 Executando testes da FASE 2 - Oleve AI System"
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
echo "📋 Testes disponíveis:"
echo "1. Teste de infraestrutura básica"
echo "2. Teste dos modelos de IA"
echo "3. Teste do pipeline com dados mock"
echo "4. Teste dos serviços (mock)"
echo "5. Todos os testes"
echo ""

read -p "Escolha o teste (1-5): " choice

case $choice in
    1)
        echo "🔍 Executando teste de infraestrutura..."
        python test_infrastructure.py
        ;;
    2)
        echo "🧠 Executando teste dos modelos de IA..."
        python test_validation_models.py
        ;;
    3)
        echo "🔄 Executando teste do pipeline..."
        python test_pipeline_mock.py
        ;;
    4)
        echo "🔧 Executando teste dos serviços..."
        python test_services.py
        ;;
    5)
        echo "🎯 Executando todos os testes..."
        echo ""
        echo "=== TESTE 1: Infraestrutura ==="
        python test_infrastructure.py
        echo ""
        echo "=== TESTE 2: Modelos de IA ==="
        python test_validation_models.py
        echo ""
        echo "=== TESTE 3: Pipeline ==="
        python test_pipeline_mock.py
        echo ""
        echo "=== TESTE 4: Serviços ==="
        python test_services.py
        ;;
    *)
        echo "❌ Opção inválida"
        exit 1
        ;;
esac

echo ""
echo "✅ Testes concluídos!"
