# Browser Automation Service MVP

Сервис эмуляции браузера на базе Camoufox для создания пользовательских сессий веб-сервисов.

## Возможности

- Генерация сессий для Idealista с детекцией капчи
- Управление concurrent браузерами (настраиваемый лимит)
- Поддержка прокси (IPS и Residential)
- Retry логика с таймаутами
- Debug логирование

## Архитектура

```
browser/
├── app/
│   ├── models/          # Pydantic модели данных
│   ├── services/        # Browser manager, Camoufox service, Backend client
│   ├── scenarios/       # Сценарии для сервисов (Idealista)
│   ├── utils/           # Logger, Captcha detector, Retry decorator
│   ├── api/             # FastAPI endpoints
│   └── config.py        # Конфигурация
├── tests/               # Тесты
└── requirements.txt     # Зависимости
```

## Установка

### 1. Клонировать репозиторий

```bash
cd /home/sergio/Local_dev/python/browser
```

### 2. Создать виртуальное окружение

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows
```

### 3. Установить зависимости

```bash
pip install -r requirements.txt
```

### 4. Скачать Camoufox браузер

```bash
python3 -m camoufox fetch
```

### 5. Настроить окружение

```bash
cp .env.example .env
# Отредактируйте .env по необходимости
```

## Запуск

```bash
# Запуск сервиса
python -m app.main

# ИЛИ с uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Сервис будет доступен на `http://localhost:8000`

## API Endpoints

### Создать сессию

```bash
POST /api/v1/session/create
Content-Type: application/json

{
  "proxy": {
    "type": "ips",
    "ip": "1.2.3.4",
    "port": 8080,
    "user_name": "user",
    "password": "pass"
  },
  "headers": {
    "User-Agent": "Mozilla/5.0..."
  },
  "service_name": "idealista"
}
```

**Ответ:**

```json
{
  "task_id": "uuid",
  "status": "pending",
  "message": "Session creation started for idealista"
}
```

### Проверить статус задачи

```bash
GET /api/v1/task/{task_id}
```

**Ответ:**

```json
{
  "task_id": "uuid",
  "status": "completed", // pending | in_progress | completed | failed
  "message": "Session created successfully"
}
```

### Health Check

```bash
GET /api/v1/health
```

**Ответ:**

```json
{
  "status": "ok",
  "active_browsers": 2,
  "max_browsers": 4
}
```

## Конфигурация

Все настройки в `.env` файле:

| Параметр                  | По умолчанию          | Описание                       |
| ------------------------- | --------------------- | ------------------------------ |
| `MAX_CONCURRENT_BROWSERS` | 4                     | Лимит одновременных браузеров  |
| `PAGE_LOAD_TIMEOUT`       | 30000                 | Таймаут загрузки страницы (мс) |
| `MAX_RETRIES`             | 3                     | Количество попыток при ошибках |
| `BROWSER_HEADLESS`        | false                 | Headless режим (true/false)    |
| `BACKEND_BASE_URL`        | http://localhost:8010 | URL бекенд-сервиса             |
| `LOG_LEVEL`               | DEBUG                 | Уровень логирования            |

## Сценарий Idealista (согласно task.md)

**Реализация:**

1. Получение прокси + хедеров + имени сервиса
2. Запуск Camoufox браузера с прокси (автогенерация User-Agent)
3. Переход на https://www.idealista.com/
4. Имитация действий пользователя:
   - Поиск input `#campoBus`
   - Ввод "Barcel" с задержкой 150мс (имитация человека)
   - Выбор первого из выпадающего списка (ArrowDown + Enter)
   - Проверка капчи
   - Клик по кнопке `#showAllLink` ("Ver las X viviendas")
   - Ожидание загрузки списка объектов
   - Клик на первый объект из списка
   - Ожидание 5 секунд
5. Детекция капчи на каждом этапе
6. Извлечение финальных cookies и headers:
   - **User-Agent** - автоматически генерируется Camoufox
   - **Referer** - динамически из текущего URL
   - **Accept-Language** - из navigator.language
   - **Cookies** - все cookies с сайта
7. Результат:
   - **Без капчи**: Отправка Session в backend `/session`
   - **С капчей**: Отправка CaptchaData в backend `/session/solve-captcha`

**Автоматическая генерация headers:**

Camoufox автоматически генерирует уникальные headers для каждой сессии:
- Реалистичный User-Agent
- GeoIP на основе proxy (timezone, locale)
- Canvas, WebGL, Audio fingerprints
- Извлечение финальных headers через JavaScript API

Пример финальных headers:
```json
{
  "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:144.0) Gecko/20100101 Firefox/144.0",
  "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
  "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
  "Accept-Encoding": "gzip, deflate, br, zstd",
  "Referer": "https://www.idealista.com/venta-viviendas/barcelona-barcelona/",
  "Connection": "keep-alive",
  "Sec-GPC": "1"
}
```

## Логирование

В MVP режиме логи выводятся в консоль с уровнем DEBUG:

```
2025-11-01 12:00:00 | INFO     | app.scenarios.idealista:execute:42 - Starting Idealista scenario
2025-11-01 12:00:02 | DEBUG    | app.services.browser_service:launch:28 - Launching browser with proxy: 1.2.3.4:8080
2025-11-01 12:00:05 | WARNING  | app.utils.captcha_detector:detect:35 - Captcha detected via selector: iframe[src*="captcha"]
```

## Технологии

- **FastAPI** - Async web framework
- **Camoufox** - Anti-detection браузер (Firefox с fingerprint injection)
- **Playwright** - Browser automation (используется Camoufox)
- **httpx** - Async HTTP client
- **Loguru** - Enhanced logging
- **Pydantic** - Data validation

## Разработка

### Структура модулей

- **models/** - Pydantic модели (Session, Proxy, Request, Response)
- **services/browser_manager.py** - Управление пулом браузеров через Semaphore
- **services/browser_service.py** - Обертка над Camoufox API
- **services/backend_client.py** - HTTP клиент для отправки данных
- **scenarios/base.py** - Абстрактный базовый класс для сценариев
- **scenarios/idealista.py** - Реализация сценария Idealista
- **utils/captcha_detector.py** - Детекция капчи (heuristics)
- **utils/retries.py** - Retry decorator с exponential backoff
- **api/routes.py** - FastAPI endpoints

### Добавление нового сценария

1. Создать файл `app/scenarios/new_service.py`
2. Наследовать от `BaseScenario`
3. Реализовать метод `execute()`
4. Добавить маршрут в `api/routes.py`

```python
from app.scenarios.base import BaseScenario

class NewServiceScenario(BaseScenario):
    async def execute(self) -> Session:
        # Ваша логика
        pass
```

## Тестирование

```bash
# Запустить тесты
pytest

# С coverage
pytest --cov=app tests/
```

## MVP Ограничения

- Без базы данных (in-memory task storage)
- Без Redis/очереди задач
- Простая эвристика детекции капчи
- Без авторизации API

## Лицензия

MIT
