# Docker Setup для Bitrix24 Chat Widget

Этот проект настроен для запуска в Docker с использованием Docker Compose.

## Структура

```
bitrix24-widget-project/
├── backend/
│   ├── Dockerfile              # Production backend
│   ├── Dockerfile.mock         # Mock N8N service
│   └── .dockerignore
├── frontend/bitrix24-chat-widget/
│   ├── Dockerfile              # Production frontend
│   ├── Dockerfile.dev          # Development frontend
│   ├── nginx.conf              # Nginx configuration
│   └── .dockerignore
├── docker-compose.yml          # Production setup
├── docker-compose.dev.yml      # Development setup
└── .env.example               # Environment variables template
```

## Быстрый старт

### 1. Подготовка

```bash
# Клонируйте проект
cd bitrix24-widget-project

# Скопируйте и настройте переменные окружения
cp .env.example .env
cp backend/.env.example backend/.env

# Отредактируйте backend/.env с вашими настройками
```

### 2. Production запуск

```bash
# Запуск всех сервисов
docker-compose up -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f
```

### 3. Development запуск

```bash
# Запуск в режиме разработки
docker-compose -f docker-compose.dev.yml up -d

# Горячая перезагрузка включена для обоих сервисов
```

### 4. Запуск с Mock N8N

```bash
# Включить mock сервис для тестирования
docker-compose --profile testing up -d

# Mock N8N будет доступен на http://localhost:8001
```

## Сервисы

| Сервис | URL | Описание |
|--------|-----|----------|
| Frontend | http://localhost:3000 | React приложение |
| Backend | http://localhost:8000 | FastAPI сервер |
| Redis | localhost:6379 | Кэш и сессии |
| Mock N8N | http://localhost:8001 | Тестовый N8N (только с --profile testing) |

## Полезные команды

```bash
# Пересборка образов
docker-compose build

# Пересборка без кэша
docker-compose build --no-cache

# Остановка всех сервисов
docker-compose down

# Остановка с удалением volumes
docker-compose down -v

# Просмотр логов конкретного сервиса
docker-compose logs -f backend
docker-compose logs -f frontend

# Выполнение команд в контейнере
docker-compose exec backend bash
docker-compose exec frontend sh

# Проверка health check
docker-compose ps
```

## Настройка переменных окружения

### Backend (.env)
```bash
# Supabase
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key

# N8N
N8N_WEBHOOK_URL=http://your-n8n-instance/webhook/bitrix24-chat

# Security
HMAC_SECRET_KEY=your_secret_key
ENCRYPTION_KEY=your_encryption_key

# CORS
ALLOWED_ORIGINS=http://localhost:3000
```

### Frontend
Переменные автоматически передаются через docker-compose.yml

## Мониторинг

### Health Checks
Все сервисы имеют встроенные health checks:

```bash
# Проверка статуса
docker-compose ps

# Детальная информация
docker inspect bitrix24-backend --format='{{.State.Health.Status}}'
```

### Логи
```bash
# Все логи
docker-compose logs

# Логи с временными метками
docker-compose logs -t

# Следить за логами в реальном времени
docker-compose logs -f
```

## Разработка

### Горячая перезагрузка
В development режиме включена горячая перезагрузка:
- Backend: uvicorn --reload
- Frontend: vite dev server

### Отладка
```bash
# Подключение к контейнеру для отладки
docker-compose exec backend bash
docker-compose exec frontend sh

# Просмотр переменных окружения
docker-compose exec backend env
```

## Производство

### Оптимизация
- Multi-stage builds для минимального размера образов
- Non-root пользователи для безопасности
- Health checks для мониторинга
- Gzip сжатие в nginx
- Кэширование статических файлов

### Безопасность
- Все сервисы запускаются от non-root пользователей
- Настроены security headers в nginx
- Изолированная Docker сеть
- Минимальные права доступа

## Troubleshooting

### Проблемы с портами
```bash
# Проверка занятых портов
netstat -tulpn | grep :3000
netstat -tulpn | grep :8000

# Изменение портов в docker-compose.yml
```

### Проблемы с сетью
```bash
# Проверка Docker сети
docker network ls
docker network inspect bitrix24-widget_bitrix24-network

# Пересоздание сети
docker-compose down
docker-compose up -d
```

### Проблемы с volumes
```bash
# Очистка volumes
docker-compose down -v
docker volume prune

# Пересборка с чистыми volumes
docker-compose up -d --build
```

### Логи ошибок
```bash
# Детальные логи
docker-compose logs --details

# Логи конкретного сервиса
docker-compose logs backend 2>&1 | grep ERROR
```
