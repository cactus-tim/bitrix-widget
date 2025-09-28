#!/usr/bin/env python3
"""
Скрипт для диагностики подключения к n8n
"""

import asyncio
import httpx
import json
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "")

async def test_n8n_connection():
    """Тестирует подключение к n8n webhook"""
    
    print("=== ДИАГНОСТИКА N8N ПОДКЛЮЧЕНИЯ ===")
    print(f"Время: {datetime.now()}")
    print(f"N8N_WEBHOOK_URL: {N8N_WEBHOOK_URL}")
    
    if not N8N_WEBHOOK_URL:
        print("❌ ОШИБКА: N8N_WEBHOOK_URL не настроен в .env файле")
        return False
    
    # Тестовый запрос
    test_payload = {
        "message_id": "test-123",
        "thread_id": "deal-test",
        "timestamp": datetime.now().isoformat(),
        "portal": {
            "portal_id": "test_portal",
            "user_id": "test_user",
            "deal_id": "test_deal"
        },
        "channel": "text",
        "payload": {
            "text": "Тестовое сообщение для проверки подключения"
        },
        "client": {
            "locale": "ru-RU",
            "tz": "Europe/Moscow",
            "user_agent": "Test-Agent/1.0"
        },
        "security": {
            "hmac_sha256": "test_signature",
            "nonce": "test_nonce"
        }
    }
    
    print("\n--- ОТПРАВКА ТЕСТОВОГО ЗАПРОСА ---")
    print(f"URL: {N8N_WEBHOOK_URL}")
    print(f"Payload: {json.dumps(test_payload, indent=2, ensure_ascii=False)}")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print("\n--- ВЫПОЛНЕНИЕ ЗАПРОСА ---")
            start_time = datetime.now()
            
            response = await client.post(
                N8N_WEBHOOK_URL,
                json=test_payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Bitrix24-Widget-Test/1.0"
                }
            )
            
            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds() * 1000
            
            print(f"✅ Запрос выполнен за {latency:.0f}ms")
            print(f"HTTP статус: {response.status_code}")
            print(f"Заголовки ответа: {dict(response.headers)}")
            
            if response.status_code == 200:
                try:
                    response_data = response.json()
                    print(f"✅ Ответ получен:")
                    print(json.dumps(response_data, indent=2, ensure_ascii=False))
                    
                    # Проверяем структуру ответа
                    if "status" in response_data:
                        if response_data["status"] == "ok":
                            print("✅ Статус ответа: OK")
                        else:
                            print(f"⚠️  Статус ответа: {response_data['status']}")
                    else:
                        print("⚠️  Поле 'status' отсутствует в ответе")
                    
                    if "reply" in response_data:
                        reply = response_data["reply"]
                        print(f"✅ Поле reply найдено: {type(reply)}")
                        
                        if isinstance(reply, dict) and "text" in reply:
                            print(f"✅ Текст ответа: {reply['text']}")
                        elif isinstance(reply, str):
                            print(f"✅ Текст ответа (строка): {reply}")
                        else:
                            print(f"⚠️  Неожиданная структура reply: {reply}")
                    else:
                        print("❌ Поле 'reply' отсутствует в ответе")
                    
                    return True
                    
                except json.JSONDecodeError as e:
                    print(f"❌ Ошибка парсинга JSON: {e}")
                    print(f"Сырой ответ: {response.text}")
                    return False
            else:
                print(f"❌ HTTP ошибка: {response.status_code}")
                print(f"Текст ошибки: {response.text}")
                return False
                
    except httpx.TimeoutException:
        print("❌ Таймаут подключения к n8n")
        return False
    except httpx.ConnectError as e:
        print(f"❌ Ошибка подключения: {e}")
        print("Возможные причины:")
        print("- n8n сервер не запущен")
        print("- Неправильный URL")
        print("- Проблемы с сетью")
        return False
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
        return False

async def test_mock_connection():
    """Тестирует подключение к мок серверу для сравнения"""
    
    print("\n\n=== ТЕСТ МОКОВОГО СЕРВЕРА ===")
    
    mock_url = "http://0.0.0.0:8001/webhook/bitrix24-chat"
    
    test_payload = {
        "message_id": "test-mock-123",
        "channel": "text",
        "payload": {
            "text": "Тестовое сообщение для мока"
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(mock_url, json=test_payload)
            
            if response.status_code == 200:
                response_data = response.json()
                print("✅ Мок сервер работает корректно:")
                print(json.dumps(response_data, indent=2, ensure_ascii=False))
                return True
            else:
                print(f"❌ Мок сервер вернул ошибку: {response.status_code}")
                return False
                
    except Exception as e:
        print(f"⚠️  Мок сервер недоступен: {e}")
        print("Это нормально, если вы не запускали мок сервер")
        return False

async def main():
    """Основная функция диагностики"""
    
    # Тестируем реальный n8n
    n8n_ok = await test_n8n_connection()
    
    # Тестируем мок для сравнения
    mock_ok = await test_mock_connection()
    
    print("\n\n=== ИТОГИ ДИАГНОСТИКИ ===")
    print(f"N8N подключение: {'✅ OK' if n8n_ok else '❌ FAILED'}")
    print(f"Mock подключение: {'✅ OK' if mock_ok else '⚠️  N/A'}")
    
    if not n8n_ok:
        print("\n🔧 РЕКОМЕНДАЦИИ ПО ИСПРАВЛЕНИЮ:")
        print("1. Проверьте что n8n сервер запущен")
        print("2. Проверьте правильность N8N_WEBHOOK_URL в .env файле")
        print("3. Проверьте что webhook в n8n настроен корректно")
        print("4. Проверьте сетевую доступность между backend и n8n")
        print("5. Проверьте логи n8n на предмет ошибок")
    
    return n8n_ok

if __name__ == "__main__":
    asyncio.run(main())
