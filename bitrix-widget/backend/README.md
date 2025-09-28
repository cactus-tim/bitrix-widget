# Bitrix24 Chat Widget Backend

FastAPI backend для виджета чата Bitrix24 с интеграцией n8n и Supabase.

## Установка и запуск

1. Установите зависимости:
```bash
pip install -r requirements.txt
```

2. Настройте переменные окружения в файле `.env`:
```bash
cp .env.example .env
# Отредактируйте .env файл с вашими настройками
```

3. Запустите сервер:
```bash
python main.py
```

Сервер будет доступен по адресу: http://localhost:8000

## API Endpoints

### POST /api/v1/message
Отправка сообщения в n8n и получение ответа.

**Request Body:**
```json
{
  "message_id": "uuid-v4",
  "thread_id": "deal-<dealId>",
  "timestamp": "2025-09-23T14:10:24Z",
  "portal": {
    "portal_id": "<bitrix24_portal_id>",
    "user_id": "<userId>",
    "deal_id": "<dealId>",
    "contact_id": "<contactId>",
    "company_id": "<companyId>"
  },
  "channel": "text|voice",
  "payload": {
    "text": "string",
    "audio": {
      "mime": "audio/webm",
      "base64": "<base64_data>"
    }
  },
  "client": {
    "locale": "ru-RU",
    "tz": "Europe/Moscow",
    "user_agent": "<UA>"
  },
  "security": {
    "hmac_sha256": "<signature>",
    "nonce": "uuid-v4"
  }
}
```

**Response:**
```json
{
  "message_id": "uuid-v4",
  "parent_message_id": "<request.message_id>",
  "status": "ok|error|partial",
  "reply": {
    "text": "string"
  },
  "error": {
    "code": null,
    "message": null,
    "retry_after_sec": null
  },
  "latency_ms": 4210
}
```

### GET /api/v1/history/{thread_id}
Получение истории сообщений для потока.

**Parameters:**
- `thread_id`: ID потока (например, "deal-123")
- `limit`: Максимальное количество сообщений (по умолчанию 50)

**Response:**
```json
{
  "thread_id": "deal-123",
  "messages": [...],
  "total": 10
}
```

### GET /health
Проверка состояния сервиса.

## Конфигурация

### Переменные окружения

- `SUPABASE_URL`: URL вашего проекта Supabase
- `SUPABASE_KEY`: Anon ключ Supabase
- `N8N_WEBHOOK_URL`: URL webhook'а n8n
- `HMAC_SECRET_KEY`: Секретный ключ для HMAC подписи
- `ENCRYPTION_KEY`: Ключ шифрования для сообщений
- `ALLOWED_ORIGINS`: Разрешенные домены для CORS
- `DEBUG`: Режим отладки (True/False)
- `HOST`: Хост для запуска сервера (по умолчанию 0.0.0.0)
- `PORT`: Порт для запуска сервера (по умолчанию 8000)

## Безопасность

- Все сообщения шифруются перед сохранением в базу данных
- Поддержка HMAC-SHA256 подписи для исходящих запросов
- Настройка CORS для ограничения доступа к API

## Интеграции

### n8n
Бэкенд отправляет запросы в n8n через webhook и обрабатывает ответы.

### Supabase
Используется для хранения зашифрованной истории диалогов.

## Логирование

Все запросы и ошибки логируются для отладки и мониторинга.

## Обработка ошибок

- Автоматический retry при сетевых ошибках (до 3 попыток)
- Таймауты (2 минуты максимум)
- Обработка ошибок 429 (rate limiting)
- Обработка серверных ошибок 5xx

