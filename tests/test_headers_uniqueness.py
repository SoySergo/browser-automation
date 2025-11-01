#!/usr/bin/env python3
"""
Тест для проверки уникальности headers в каждой сессии.
Запускает 2 сессии и сравнивает их User-Agent и другие параметры.
"""

import asyncio
import json
from app.models.session import Proxy, ProxyType
from app.services.browser_service import BrowserService
from app.utils.logger import log


async def create_session(session_id: int, proxy: Proxy):
    """Создать сессию и получить headers"""
    print(f"\n{'='*60}")
    print(f"Session #{session_id}")
    print(f"{'='*60}")
    
    # Создаем browser service (headers пустые - Camoufox сам сгенерирует все)
    browser_service = BrowserService(proxy, {})
    
    try:
        # Запускаем браузер
        await browser_service.launch()
        
        # Переходим на страницу
        await browser_service.navigate("https://www.idealista.com/")
        
        # Ждем немного
        await asyncio.sleep(2)
        
        # Получаем headers (они генерируются динамически)
        headers = await browser_service.get_headers()
        
        print(f"\nUser-Agent: {headers.get('User-Agent', 'N/A')}")
        print(f"Accept-Language: {headers.get('Accept-Language', 'N/A')}")
        print(f"Referer: {headers.get('Referer', 'N/A')}")
        
        return headers
        
    finally:
        await browser_service.close()


async def main():
    """Главная функция"""
    print("\n" + "="*60)
    print("ТЕСТ УНИКАЛЬНОСТИ HEADERS")
    print("="*60)
    print("\nCamoufox автоматически генерирует уникальные headers для каждой сессии:")
    print("- User-Agent (реалистичный и уникальный)")
    print("- Accept-Language (на основе geoip прокси)")
    print("- Canvas, WebGL, Audio fingerprints")
    print("- Timezone и locale")
    
    # Используем тот же прокси из test_request.json
    proxy = Proxy(
        type=ProxyType.IPS,
        ip="212.118.61.38",
        port=12323,
        user_name="14a67729ce636",
        password="625ecc10ef"
    )
    
    # Создаем 2 сессии
    print("\n\nСоздаем 2 сессии с одним и тем же прокси...")
    
    headers1 = await create_session(1, proxy)
    headers2 = await create_session(2, proxy)
    
    # Сравниваем
    print(f"\n{'='*60}")
    print("СРАВНЕНИЕ HEADERS")
    print(f"{'='*60}")
    
    ua1 = headers1.get('User-Agent', '')
    ua2 = headers2.get('User-Agent', '')
    
    print(f"\nUser-Agent Session 1:\n{ua1}")
    print(f"\nUser-Agent Session 2:\n{ua2}")
    
    if ua1 != ua2:
        print("\n✅ User-Agent различается между сессиями!")
    else:
        print("\n⚠️  User-Agent одинаковый (может быть редко)")
    
    # Referer всегда будет уникальным из-за текущего URL
    ref1 = headers1.get('Referer', '')
    ref2 = headers2.get('Referer', '')
    
    print(f"\nReferer Session 1: {ref1}")
    print(f"Referer Session 2: {ref2}")
    
    if ref1 == ref2:
        print("✅ Referer одинаковый (правильно, т.к. это домашняя страница)")
    
    # Сохраняем для сравнения
    comparison = {
        "session_1": {
            "user_agent": ua1,
            "accept_language": headers1.get('Accept-Language', ''),
            "referer": ref1
        },
        "session_2": {
            "user_agent": ua2,
            "accept_language": headers2.get('Accept-Language', ''),
            "referer": ref2
        },
        "note": "Camoufox генерирует уникальные User-Agent для каждой сессии"
    }
    
    with open('files/headers_comparison.json', 'w', encoding='utf-8') as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print("✅ Результаты сохранены в files/headers_comparison.json")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    asyncio.run(main())
