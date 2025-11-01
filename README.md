# Browser Automation Service MVP

Сервис эмуляции браузера на базе Camoufox для создания пользовательских сессий веб-сервисов.

## Возможности

- Генерация сессий для Idealista с детекцией капчи
- Управление concurrent браузерами (настраиваемый лимит)
- Поддержка прокси (IPS и Residential)
- Retry логика с таймаутами
- Debug логирование
- **Debug режим с автоматическими скриншотами**
- **Production режим с headless браузером**
- **Настраиваемые задержки для имитации реального пользователя**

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

### Вариант 1: Docker (рекомендуется)

```bash
# Запустить сервис в контейнере
docker-compose up -d --build

# Проверить статус
curl http://localhost:8030/api/v1/health

# Просмотр логов
docker-compose logs -f

# Остановить
docker-compose down
```

Подробная документация: [docs/DOCKER.md](docs/DOCKER.md)

### Вариант 2: Локальный запуск

#### Production режим (по умолчанию)
```bash
# Headless браузер, без скриншотов, реалистичные задержки, минимальное логирование
uvicorn app.main:app --reload --host 0.0.0.0 --port 8030
```

#### Debug режим
```bash
# Headless браузер, скриншоты перед/после каждого действия, увеличенные задержки, подробное логирование
DEBUG_MODE=True uvicorn app.main:app --reload --host 0.0.0.0 --port 8030
```

Или создайте `.env` файл:
```bash
DEBUG_MODE=True
```

Сервис будет доступен на `http://localhost:8030`

### Скриншоты в Debug режиме

При включенном `DEBUG_MODE=True` скриншоты автоматически сохраняются:
```
files/debug/screenshots/
├── iteration_001/
│   ├── 01_before_navigate_to_homepage.png
│   ├── 01_after_navigate_to_homepage.png
│   ├── 02_before_accept_cookies.png
│   ├── 02_after_accept_cookies.png
│   ├── 03_before_search_barcelona.png
│   ├── 03_after_search_barcelona.png
│   └── ...
├── iteration_002/
└── ...
```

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
| `DEBUG_MODE`              | False                 | Debug режим (скриншоты, подробное логирование) |
| `MAX_CONCURRENT_BROWSERS` | 4                     | Лимит одновременных браузеров  |
| `QUEUE_MAX_SIZE`          | 500                   | Максимальный размер очереди задач |
| `QUEUE_WORKERS`           | 4                     | Количество worker-ов для обработки очереди |
| `PAGE_LOAD_TIMEOUT`       | 30000                 | Таймаут загрузки страницы (мс) |
| `MAX_RETRIES`             | 3                     | Количество попыток при ошибках |
| `BROWSER_HEADLESS`        | True                  | Headless режим (всегда headless) |
| `BACKEND_BASE_URL`        | http://localhost:8010 | URL бекенд-сервиса             |
| `LOG_LEVEL`               | INFO                  | Уровень логирования (INFO в prod, DEBUG в debug) |

### Настройка задержек

**Production режим (реалистичные задержки пользователя):**
- `DELAY_BETWEEN_ACTIONS`: 1.5s
- `DELAY_AFTER_NAVIGATION`: 2.0s
- `DELAY_AFTER_TYPING`: 1.0s
- `DELAY_AFTER_CLICK`: 1.5s
- `DELAY_ON_PROPERTY_LIST`: 3.0s
- `DELAY_ON_PROPERTY_PAGE`: 5.0s

**Debug режим (увеличенные задержки для наблюдения):**
- `DEBUG_DELAY_BETWEEN_ACTIONS`: 5.0s
- `DEBUG_DELAY_AFTER_NAVIGATION`: 5.0s
- `DEBUG_DELAY_AFTER_TYPING`: 2.5s
- `DEBUG_DELAY_AFTER_CLICK`: 4.0s
- `DEBUG_DELAY_ON_PROPERTY_LIST`: 10.0s
- `DEBUG_DELAY_ON_PROPERTY_PAGE`: 10.0s

Все задержки можно переопределить в `.env` файле.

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

Все тесты находятся в директории `tests/`:

```bash
# Запустить все тесты
cd tests
./run_tests.sh

# Запустить конкретный тест
./run_tests.sh test_queue_complete.py

# Тест очереди на 1000 запросов (проверка лимита 500 и ошибки 429)
python test_queue_complete.py
```

**Основные тесты:**
- `test_queue_complete.py` - Полное тестирование очереди (FIFO, переполнение на 1000 запросах, обработка ошибок)
- `test_queue_mock.py` - Тестирование с mock endpoint
- `test_implementation.py` - Тестирование основной функциональности
- `test_headers_uniqueness.py` - Проверка уникальности заголовков

**Тестирование Docker:**
```bash
# Запустить сервис в Docker
docker-compose up -d

# Запустить тесты против Docker
cd tests
python test_queue_complete.py
```

## MVP Ограничения

- Без базы данных (in-memory task storage)
- Без Redis/очереди задач
- Простая эвристика детекции капчи
- Без авторизации API

## Лицензия

MIT
