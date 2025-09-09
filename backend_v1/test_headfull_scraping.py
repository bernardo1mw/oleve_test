#!/usr/bin/env python3
"""
Script para testar o scraping no modo headfull (com interface gráfica)
"""

import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from app.executors.scraping_executor import ScrapingExecutor
from app.executors.warmup_executor import WarmupExecutor
from app.executors.validation_executor import ValidationExecutor
from app.core.config import settings


async def test_warmup_headfull():
    """Testa o warmup no modo headfull"""
    print("🔥 Testando Warmup no modo HEADFULL...")
    print("=" * 50)

    # Configurar para modo headfull
    os.environ["PLAYWRIGHT_HEADLESS"] = "false"

    # Criar contexto de teste
    context = {
        "prompt_id": "test_warmup_123",
        "prompt_text": "boho minimalist bedroom",
        "warmup_mode": "light",
        "correlation_id": "test_correlation_123",
    }

    # Criar executor
    executor = WarmupExecutor(context["prompt_id"], context["correlation_id"])

    try:
        print("🚀 Iniciando warmup...")
        print("📱 Uma janela do navegador será aberta")
        print("👀 Você pode acompanhar o processo visualmente")
        print("⏱️  Aguarde o login e as atividades de warmup...")

        # Executar warmup
        result = await executor.run(context)

        print("✅ Warmup concluído com sucesso!")
        print(f"🍪 Cookies salvos: {len(result.get('pinterest_cookies', []))}")
        print(f"🔗 Sessão Pinterest: {result.get('pinterest_session', False)}")

        return result

    except Exception as e:
        print(f"❌ Erro no warmup: {str(e)}")
        return None


async def test_scraping_headfull():
    """Testa o scraping no modo headfull"""
    print("\n🕷️  Testando Scraping no modo HEADFULL...")
    print("=" * 50)

    # Configurar para modo headfull
    os.environ["PLAYWRIGHT_HEADLESS"] = "false"

    # Criar contexto de teste
    context = {
        "prompt_id": "test_scraping_123",
        "prompt_text": "boho minimalist bedroom",
        "correlation_id": "test_correlation_456",
        "pinterest_cookies": [],  # Simular cookies vazios para teste
        "pinterest_session": True,
    }

    # Criar executor
    executor = ScrapingExecutor(context["prompt_id"], context["correlation_id"])

    try:
        print("🚀 Iniciando scraping...")
        print("📱 Uma janela do navegador será aberta")
        print("👀 Você pode acompanhar o processo de busca e coleta de pins")
        print("⏱️  Aguarde o carregamento das páginas...")

        # Executar scraping
        result = await executor.run(context)

        print("✅ Scraping concluído com sucesso!")
        print(f"📌 Pins encontrados: {len(result.get('scraped_pins', []))}")
        print(f"🔢 Total de pins: {result.get('pin_count', 0)}")

        # Mostrar alguns pins encontrados
        pins = result.get("scraped_pins", [])
        if pins:
            print("\n📋 Primeiros pins encontrados:")
            for i, pin in enumerate(pins[:3], 1):
                print(f"  {i}. {pin.get('title', 'Sem título')[:50]}...")
                print(f"     URL: {pin.get('pin_url', 'N/A')[:60]}...")

        return result

    except Exception as e:
        print(f"❌ Erro no scraping: {str(e)}")
        return None


async def test_validation_headfull():
    """Testa a validação no modo headfull"""
    print("\n🤖 Testando Validation no modo HEADFULL...")
    print("=" * 50)
    
    # Criar contexto de teste com pins simulados
    context = {
        "prompt_id": "test_validation_123",
        "prompt_text": "boho minimalist bedroom",
        "correlation_id": "test_correlation_validation",
        "scraped_pins": [
            {
                "pin_url": "https://www.pinterest.com/pin/123456789/",
                "image_url": "https://i.pinimg.com/564x/test1.jpg",
                "title": "Boho Minimalist Bedroom Ideas",
                "description": "Beautiful minimalist bedroom with boho touches"
            },
            {
                "pin_url": "https://www.pinterest.com/pin/987654321/",
                "image_url": "https://i.pinimg.com/564x/test2.jpg",
                "title": "Modern Bedroom Design",
                "description": "Clean and modern bedroom design"
            }
        ],
        "pin_count": 2
    }
    
    # Criar executor
    executor = ValidationExecutor(context["prompt_id"], context["correlation_id"])
    
    try:
        print("🚀 Iniciando validação...")
        print("🤖 Processando imagens com IA (CLIP)...")
        print("⏱️  Aguarde o processamento das imagens...")
        
        # Executar validação
        result = await executor.run(context)
        
        print("✅ Validação concluída com sucesso!")
        print(f"📊 Pins validados: {len(result.get('validated_pins', []))}")
        print(f"🎯 Score médio: {result.get('average_score', 0):.2f}")
        
        # Mostrar resultados da validação
        validated_pins = result.get('validated_pins', [])
        if validated_pins:
            print("\n📋 Resultados da validação:")
            for i, pin in enumerate(validated_pins, 1):
                score = pin.get('match_score', 0)
                status = pin.get('status', 'unknown')
                print(f"  {i}. Score: {score:.2f} | Status: {status}")
                print(f"     Título: {pin.get('title', 'Sem título')[:50]}...")
        
        return result
        
    except Exception as e:
        print(f"❌ Erro na validação: {str(e)}")
        return None


async def test_full_pipeline_headfull():
    """Testa o pipeline completo no modo headfull"""
    print("\n🔄 Testando Pipeline Completo no modo HEADFULL...")
    print("=" * 50)

    # Configurar para modo headfull
    os.environ["PLAYWRIGHT_HEADLESS"] = "false"

    # Criar contexto de teste
    context = {
        "prompt_id": "test_pipeline_123",
        "prompt_text": "tribal arm tattoo",
        "warmup_mode": "light",
        "correlation_id": "test_correlation_789",
    }

    try:
        print("🚀 Iniciando pipeline completo...")
        print("📱 Janelas do navegador serão abertas para warmup e scraping")
        print("🤖 Validação será executada com IA (CLIP)")
        print("👀 Você pode acompanhar todo o processo visualmente")

        # 1. Warmup
        print("\n1️⃣ Executando Warmup...")
        warmup_executor = WarmupExecutor(
            context["prompt_id"], context["correlation_id"]
        )
        warmup_result = await warmup_executor.run(context)

        if not warmup_result:
            print("❌ Warmup falhou, interrompendo pipeline")
            return

        print("✅ Warmup concluído!")
        print(f"🍪 Cookies salvos: {len(warmup_result.get('pinterest_cookies', []))}")

        # 2. Scraping
        print("\n2️⃣ Executando Scraping...")
        scraping_executor = ScrapingExecutor(
            context["prompt_id"], context["correlation_id"]
        )
        scraping_result = await scraping_executor.run(warmup_result)

        if not scraping_result:
            print("❌ Scraping falhou, interrompendo pipeline")
            return

        print("✅ Scraping concluído!")
        print(f"📌 Pins encontrados: {len(scraping_result.get('scraped_pins', []))}")

        # 3. Validation
        print("\n3️⃣ Executando Validation...")
        validation_executor = ValidationExecutor(
            context["prompt_id"], context["correlation_id"]
        )
        validation_result = await validation_executor.run(scraping_result)

        if not validation_result:
            print("❌ Validation falhou, interrompendo pipeline")
            return

        print("✅ Validation concluída!")
        print(f"🎯 Pins validados: {len(validation_result.get('validated_pins', []))}")
        print(f"📊 Score médio: {validation_result.get('average_score', 0):.2f}")

        # Resumo final
        print("\n🎉 Pipeline completo concluído com sucesso!")
        print("=" * 50)
        print("📊 RESUMO FINAL:")
        print(f"   🔥 Warmup: ✅ Concluído")
        print(f"   🕷️  Scraping: ✅ {len(scraping_result.get('scraped_pins', []))} pins")
        print(f"   🤖 Validation: ✅ {len(validation_result.get('validated_pins', []))} pins validados")

        # Mostrar alguns resultados da validação
        validated_pins = validation_result.get('validated_pins', [])
        if validated_pins:
            print("\n🏆 TOP 3 PINS VALIDADOS:")
            for i, pin in enumerate(validated_pins[:3], 1):
                score = pin.get('match_score', 0)
                status = pin.get('status', 'unknown')
                title = pin.get('title', 'Sem título')[:40]
                url = pin.get('pin_url', 'N/A')[:60]
                print(f"   {i}. Score: {score:.2f} | {status.upper()} | {title}... | {url}...")

    except Exception as e:
        print(f"❌ Erro no pipeline: {str(e)}")
        import traceback
        traceback.print_exc()


async def main():
    """Função principal"""
    print("🎭 TESTE DE SCRAPING NO MODO HEADFULL")
    print("=" * 60)
    print("Este script permite testar o scraping com interface gráfica")
    print("Você poderá ver o navegador funcionando em tempo real")
    print("=" * 60)

    # Verificar se as credenciais estão configuradas
    print(f"🔍 Verificando credenciais...")
    print(
        f"   PINTEREST_USERNAME: {'✅ Configurado' if settings.PINTEREST_USERNAME else '❌ Não configurado'}"
    )
    print(
        f"   PINTEREST_PASSWORD: {'✅ Configurado' if settings.PINTEREST_PASSWORD else '❌ Não configurado'}"
    )

    # Verificar também nas variáveis de ambiente diretamente
    env_username = os.getenv("PINTEREST_USERNAME")
    env_password = os.getenv("PINTEREST_PASSWORD")
    print(
        f"   ENV PINTEREST_USERNAME: {'✅ Configurado' if env_username else '❌ Não configurado'}"
    )
    print(
        f"   ENV PINTEREST_PASSWORD: {'✅ Configurado' if env_password else '❌ Não configurado'}"
    )

    if not settings.PINTEREST_USERNAME or not settings.PINTEREST_PASSWORD:
        print("\n⚠️  ATENÇÃO: Credenciais do Pinterest não configuradas!")
        print("Configure PINTEREST_USERNAME e PINTEREST_PASSWORD no .env")
        print("Para teste apenas de scraping, você pode pular o warmup")

        choice = input("\nDeseja continuar apenas com o teste de scraping? (s/n): ")
        if choice.lower() == "s":
            await test_scraping_headfull()
        else:
            print("❌ Teste cancelado")
            return
    else:
        print("✅ Credenciais do Pinterest configuradas")

        # Menu de opções
        print("\nEscolha o teste:")
        print("1. Apenas Warmup")
        print("2. Apenas Scraping")
        print("3. Apenas Validation")
        print("4. Pipeline Completo (Warmup + Scraping + Validation)")
        print("5. Sair")

        choice = input("\nDigite sua escolha (1-5): ")

        if choice == "1":
            await test_warmup_headfull()
        elif choice == "2":
            await test_scraping_headfull()
        elif choice == "3":
            await test_validation_headfull()
        elif choice == "4":
            await test_full_pipeline_headfull()
        elif choice == "5":
            print("👋 Saindo...")
        else:
            print("❌ Opção inválida")


if __name__ == "__main__":
    # Configurar variáveis de ambiente para teste
    os.environ["ENVIRONMENT"] = "development"
    os.environ["LOG_LEVEL"] = "INFO"

    # Executar teste
    asyncio.run(main())
