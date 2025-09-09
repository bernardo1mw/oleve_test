#!/usr/bin/env python3
"""
Teste rápido do scraping no modo headfull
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

async def quick_scraping_test():
    """Teste rápido de scraping com interface gráfica"""
    
    # Configurar para modo headfull
    os.environ['PLAYWRIGHT_HEADLESS'] = 'false'
    
    print("🎭 TESTE RÁPIDO - SCRAPING HEADFULL")
    print("=" * 40)
    print("📱 Uma janela do navegador será aberta")
    print("👀 Você pode ver o processo de scraping em tempo real")
    print("⏱️  Aguarde o carregamento...")
    
    try:
        from app.executors.scraping_executor import ScrapingExecutor
        
        # Contexto de teste
        context = {
            "prompt_id": "quick_test_123",
            "prompt_text": "minimalist bedroom",
            "correlation_id": "quick_correlation_123",
            "pinterest_cookies": [],
            "pinterest_session": True
        }
        
        # Executar scraping
        executor = ScrapingExecutor(context["prompt_id"], context["correlation_id"])
        result = await executor.run(context)
        
        print("✅ Scraping concluído!")
        print(f"📌 Pins encontrados: {len(result.get('scraped_pins', []))}")
        
        # Mostrar alguns resultados
        pins = result.get('scraped_pins', [])
        if pins:
            print("🔍 Pins:\n")
            print(pins)
            print("\n\n📋 Primeiros pins:")
            for i, pin in enumerate(pins[:3], 1):
                title = pin.get('title', 'Sem título')
                description = pin.get('description', 'Sem descrição')
                print(f"  {i}. Título: '{title}'")
                print(f"     Descrição: '{description[:50]}...'")
                print(f"     URL: {pin.get('pin_url', 'N/A')[:60]}...")
                print()
        
    except Exception as e:
        print(f"❌ Erro: {str(e)}")

if __name__ == "__main__":
    asyncio.run(quick_scraping_test())

