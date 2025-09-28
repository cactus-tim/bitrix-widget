# Руководство по развертыванию Bitrix24 Chat Widget

## Обзор проекта

Проект состоит из трех основных компонентов:
1. **Frontend (React)** - пользовательский интерфейс виджета чата
2. **Backend (FastAPI)** - API сервер для обработки запросов
3. **Mock N8N Server** - имитация сервиса n8n для демонстрации

## Структура проекта

```
bitrix24-widget-project/
├── backend/
│   ├── main.py              # Основной файл FastAPI приложения
│   ├── models.py            # Модели данных
│   ├── config.py            # Конфигурация
│   ├── security.py          # Модуль безопасности (HMAC, шифрование)
│   ├── database.py          # Работа с Supabase
│   ├── n8n_client.py        # Клиент для n8n
│   ├── mock_n8n.py          # Мок-сервер n8n
│   ├── requirements.txt     # Зависимости Python
│   ├── .env                 # Переменные окружения
│   └── README.md            # Документация бэкенда
└── frontend/
    └── bitrix24-chat-widget/
        ├── src/
        │   ├── components/
        │   │   ├── ChatWidget.jsx      # Основной компонент чата
        │   │   └── BitrixContext.jsx   # Контекст Bitrix24
        │   ├── hooks/
        │   │   └── useAudioRecorder.js # Хук для записи аудио
        │   ├── lib/
        │   │   └── api.js              # API клиент
        │   └── App.jsx                 # Главный компонент
        ├── dist/                       # Собранные файлы
        ├── package.json
        └── README.md                   # Документация фронтенда
```

## Развертывание

### 1. Подготовка окружения

#### Backend
```bash
cd backend
pip install -r requirements.txt
```

#### Frontend
```bash
cd frontend/bitrix24-chat-widget
pnpm install
pnpm run build
```

### 2. Конфигурация

Настройте переменные окружения в `backend/.env`:

```env
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key

# N8N Configuration
N8N_WEBHOOK_URL=https://your-n8n-instance.com/webhook/bitrix24-chat

# Security
HMAC_SECRET_KEY=your_super_secret_hmac_key_here
ENCRYPTION_KEY=your_32_character_encryption_key

# CORS Configuration
ALLOWED_ORIGINS=*.bitrix24.ru,*.bitrix24.com,*.bitrix24.net

# Application Configuration
DEBUG=False
HOST=0.0.0.0
PORT=8000
```

### 3. Запуск сервисов

#### Backend (FastAPI)
```bash
cd backend
python main.py
```
Сервер будет доступен на порту 8000.

#### Mock N8N (для тестирования)
```bash
cd backend
python mock_n8n.py
```
Мок-сервер будет доступен на порту 8001.

#### Frontend (для разработки)
```bash
cd frontend/bitrix24-chat-widget
pnpm run dev --host
```
Фронтенд будет доступен на порту 5173.

### 4. Развертывание в продакшене

#### Backend
Рекомендуется использовать:
- **Docker** для контейнеризации
- **Gunicorn** или **Uvicorn** для production сервера
- **Nginx** как reverse proxy
- **SSL/TLS** сертификаты

Пример запуска с Uvicorn:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

#### Frontend
Собранные файлы из папки `dist/` можно разместить на:
- **CDN** (CloudFlare, AWS CloudFront)
- **Static hosting** (Netlify, Vercel)
- **Web server** (Nginx, Apache)

## Интеграция с Bitrix24

### 1. Создание приложения в Bitrix24

1. Перейдите в Bitrix24 Marketplace
2. Создайте новое приложение
3. Настройте права доступа:
   - `crm` - доступ к CRM
   - `user` - информация о пользователе

### 2. Настройка виджета

В настройках приложения укажите:
- **Placement**: `CRM_DEAL_DETAIL` (карточка сделки)
- **Handler URL**: URL вашего фронтенда
- **Size**: `{ "width": 400, "height": 600 }`

### 3. Получение контекста

Виджет автоматически получает контекст из Bitrix24:
```javascript
// Автоматически извлекается в BitrixContext.jsx
const placement = window.BX24.placement.info();
const context = {
  portalId: window.BX24.getDomain(),
  userId: window.BX24.user.id,
  dealId: placement.options?.DEAL_ID,
  contactId: placement.options?.CONTACT_ID,
  companyId: placement.options?.COMPANY_ID
};
```

## Интеграция с n8n

### 1. Создание workflow в n8n

1. Создайте новый workflow
2. Добавьте Webhook node с URL: `/webhook/bitrix24-chat`
3. Настройте обработку входящих данных
4. Добавьте интеграцию с ИИ (OpenAI, Claude, etc.)
5. Настройте ответ в формате:

```json
{
  "message_id": "uuid-v4",
  "status": "ok",
  "reply": {
    "text": "Ответ ИИ-ассистента"
  }
}
```

### 2. Настройка безопасности

Для production рекомендуется:
- Проверка HMAC подписи
- Rate limiting
- IP whitelist
- HTTPS only

## Интеграция с Supabase

### 1. Создание таблицы

```sql
CREATE TABLE chat_messages (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  message_id VARCHAR NOT NULL,
  thread_id VARCHAR NOT NULL,
  deal_id VARCHAR NOT NULL,
  user_id VARCHAR NOT NULL,
  channel VARCHAR NOT NULL,
  encrypted_content TEXT NOT NULL,
  status VARCHAR NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  processed_at TIMESTAMP WITH TIME ZONE,
  latency_ms INTEGER
);

-- Индексы для быстрого поиска
CREATE INDEX idx_chat_messages_thread_id ON chat_messages(thread_id);
CREATE INDEX idx_chat_messages_deal_id ON chat_messages(deal_id);
CREATE INDEX idx_chat_messages_created_at ON chat_messages(created_at);
```

### 2. Настройка RLS (Row Level Security)

```sql
-- Включить RLS
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;

-- Политика доступа (пример)
CREATE POLICY "Users can access their own messages" ON chat_messages
  FOR ALL USING (user_id = auth.jwt() ->> 'user_id');
```

## Мониторинг и логирование

### Метрики для отслеживания:
- Latency (p50, p90, p99)
- Error rate
- Доля таймаутов
- Количество сообщений в день

### Логирование:
- Все запросы и ответы
- Ошибки и исключения
- Время обработки
- Использование ресурсов

## Безопасность

### Рекомендации:
1. **HTTPS** для всех соединений
2. **HMAC подпись** для всех запросов
3. **Шифрование** сообщений в базе данных
4. **Rate limiting** для предотвращения злоупотреблений
5. **CORS** настройка только для доменов Bitrix24
6. **Валидация** всех входящих данных
7. **Логирование** подозрительной активности

## Тестирование

### Unit тесты
```bash
# Backend
cd backend
pytest

# Frontend
cd frontend/bitrix24-chat-widget
pnpm test
```

### Integration тесты
- Тестирование API endpoints
- Тестирование интеграции с n8n
- Тестирование UI компонентов

### E2E тесты
- Полный цикл отправки сообщения
- Тестирование в контексте Bitrix24
- Тестирование голосовых сообщений

## Поддержка и обслуживание

### Регулярные задачи:
1. Обновление зависимостей
2. Мониторинг производительности
3. Резервное копирование данных
4. Проверка логов на ошибки
5. Обновление SSL сертификатов

### Масштабирование:
- Горизонтальное масштабирование backend
- CDN для статических файлов
- Кэширование часто используемых данных
- Оптимизация базы данных

