# 📋 MVP CHECKLIST: Browser Automation Service

**Дата:** 2025-11-01
**Цель:** Рабочий сервис генерации сессий для Idealista
**Статус:** Код реализован, требуется тестирование

---

## ✅ ЗАВЕРШЕНО: Реализация кода

### Сценарий Idealista (согласно task.md)

**Файлы:**
- [app/scenarios/idealista.py](../../app/scenarios/idealista.py) - реализован полностью
- [app/scenarios/idealista_selectors.py](../../app/scenarios/idealista_selectors.py) - селекторы из task.md
- [app/services/browser_service.py](../../app/services/browser_service.py) - автогенерация headers

**Реализованная логика:**

1. ✅ Открытие https://www.idealista.com/
2. ✅ Поиск input `#campoBus`
3. ✅ Ввод "Barcel" с имитацией человека (delay 150ms)
4. ✅ Выбор первого из выпадающего списка (ArrowDown + Enter)
5. ✅ Проверка капчи на каждом шаге
6. ✅ Поиск и клик по кнопке `#showAllLink`
7. ✅ Ожидание загрузки списка объектов
8. ✅ Поиск первого объекта (`main section:first-of-type article:first-of-type a`)
9. ✅ Клик на первый объект
10. ✅ Ожидание 5 секунд
11. ✅ Извлечение финальных cookies и headers
12. ✅ Отправка сессии в backend

**Автоматическая генерация headers:**

- ✅ Camoufox автоматически генерирует User-Agent
- ✅ GeoIP на основе proxy (timezone, locale)
- ✅ Извлечение реальных headers через `navigator.userAgent`
- ✅ Динамический Referer из текущего URL
- ✅ Accept-Language из `navigator.language`

**Финальная структура сессии:**

```python
{
    "session_type": "ips_session",  # или "residential_session"
    "platform": "idealista",
    "proxy": {
        "ip": "212.118.61.38",
        "port": 12323,
        "user_name": "14a67729ce636",
        "password": "625ecc10ef"
    },
    "headers": {
        "User-Agent": "Mozilla/5.0 (...)",  # автогенерация
        "Accept": "text/html,application/xhtml+xml,...",
        "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Referer": "https://www.idealista.com/...",  # динамически
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Priority": "u=0, i",
        "Sec-GPC": "1"  # опционально
    },
    "cookies": {
        "datadome": "...",
        "PARAGLIDE_LOCALE": "es",
        "userUUID": "...",
        "SESSION": "...",
        # ... все cookies с сайта
    },
    "status": "completed"
}
```

---

## 🧪 ФАЗА 3: Тестирование (СЛЕДУЮЩИЙ ШАГ)

### Шаг 3.1: Подготовка

- [ ] **Убедиться что Camoufox загружен**
  ```bash
  python3 -m camoufox fetch
  ls ~/.camoufox/  # должна быть папка
  ```

- [ ] **Проверить .env файл**
  ```bash
  cat .env
  # BROWSER_HEADLESS=false  (для визуального контроля)
  # LOG_LEVEL=DEBUG
  # PAGE_LOAD_TIMEOUT=30000
  ```

- [ ] **Активировать venv**
  ```bash
  cd /home/sergio/Local_dev/python/browser
  source venv/bin/activate
  ```

### Шаг 3.2: Запуск сервиса

- [ ] **Запустить**
  ```bash
  python -m app.main
  ```

- [ ] **Проверить вывод**
  - Должен появиться баннер "Starting Browser Automation Service"
  - "Uvicorn running on http://0.0.0.0:8000"
  - Без ошибок

- [ ] **Проверить health endpoint**
  ```bash
  curl http://localhost:8000/api/v1/health
  # Ожидается: {"status": "ok", "active_browsers": 0, "max_browsers": 4}
  ```

### Шаг 3.3: Тестовый запрос

- [ ] **Создать test_request.json**
  ```bash
  cat > test_request.json << 'EOF'
  {
    "proxy": {
      "type": "ips",
      "ip": "212.118.61.38",
      "port": 12323,
      "user_name": "14a67729ce636",
      "password": "625ecc10ef"
    },
    "headers": {
      "Sec-GPC": "1"
    },
    "service_name": "idealista"
  }
  EOF
  ```

- [ ] **Отправить запрос**
  ```bash
  curl -X POST http://localhost:8000/api/v1/session/create \
    -H "Content-Type: application/json" \
    -d @test_request.json
  ```

- [ ] **Проверить ответ**
  - Должен вернуть `task_id` (UUID)
  - `status: "pending"`
  - Скопировать task_id

### Шаг 3.4: Наблюдение

- [ ] **Наблюдать за браузером** (BROWSER_HEADLESS=false)
  - Браузер открывается
  - Переходит на idealista.com
  - Вводит "Barcel" в поле поиска
  - Выбирает первое из списка
  - Кликает на "Ver las X viviendas"
  - Открывает первый объект
  - Ждет 5 секунд
  - Закрывается

- [ ] **Проверить логи сервиса**
  ```
  INFO: Starting Idealista scenario (task.md implementation)
  INFO: Navigating to homepage: https://www.idealista.com
  INFO: Searching for Barcelona (entering 'Barcel')
  DEBUG: Typing 'Barcel' into search field
  INFO: Barcelona search completed successfully
  INFO: Clicking 'Ver las X viviendas' button
  INFO: Opening first property from list
  INFO: Waiting 5 seconds before extracting session data
  INFO: Idealista scenario completed successfully
  ```

### Шаг 3.5: Проверка статуса

- [ ] **Проверить статус задачи**
  ```bash
  # Заменить {task_id} на реальный
  curl http://localhost:8000/api/v1/task/{task_id}
  ```

- [ ] **Ожидаемый результат**
  ```json
  {
    "task_id": "...",
    "status": "completed",
    "message": "Session created successfully"
  }
  ```

### Шаг 3.6: Проверка обработки ошибок

- [ ] **Несуществующий task_id**
  ```bash
  curl http://localhost:8000/api/v1/task/00000000-0000-0000-0000-000000000000
  # Ожидается: {"detail": "Task not found"}
  ```

- [ ] **Неподдерживаемый сервис**
  ```bash
  curl -X POST http://localhost:8000/api/v1/session/create \
    -H "Content-Type: application/json" \
    -d '{"proxy": {"type": "ips", "ip": "127.0.0.1", "port": 8080}, "headers": {}, "service_name": "facebook"}'
  # Ожидается: {"detail": "Unsupported service: facebook"}
  ```

---

## 🐛 ФАЗА 4: Обработка edge cases (опционально для MVP)

### Возможные проблемы

1. **Селекторы не работают** → idealista.com изменил структуру
   - Решение: обновить [idealista_selectors.py](../../app/scenarios/idealista_selectors.py)
   - Использовать альтернативные селекторы из комментариев

2. **Капча появляется** → детектор обнаружит и отправит в backend
   - Проверить логи: "WARNING: Captcha detected"
   - Данные отправятся на `/session/solve-captcha`

3. **Таймаут** → retry до 3 раз (@retry_on_failure)
   - Проверить PAGE_LOAD_TIMEOUT в .env
   - Увеличить timeout если нужно

4. **Proxy не работает** → ошибка подключения
   - Проверить валидность proxy из task.md
   - Попробовать другой proxy

---

## 🚦 ФАЗА 5: Concurrent запросы (опционально)

- [ ] **Отправить 4-6 запросов одновременно**
  ```bash
  for i in {1..6}; do
    curl -X POST http://localhost:8000/api/v1/session/create \
      -H "Content-Type: application/json" \
      -d @test_request.json > /dev/null 2>&1 &
  done
  ```

- [ ] **Проверить health**
  ```bash
  curl http://localhost:8000/api/v1/health
  # active_browsers должен быть <= 4
  ```

- [ ] **После завершения всех задач**
  ```bash
  curl http://localhost:8000/api/v1/health
  # active_browsers должен быть 0
  ```

---

## 🎉 MVP READY - Критерии готовности

- [x] **Код реализован** ✅
  - Сценарий Idealista согласно task.md
  - Автогенерация headers через Camoufox
  - Извлечение финальных cookies/headers
  - Отправка сессии в backend

- [ ] **Функциональность протестирована**
  - Браузер проходит все шаги
  - Сессия создается успешно
  - Headers и cookies извлекаются

- [ ] **Надежность**
  - Минимум 7 из 10 запусков успешны
  - Капча детектируется если появляется
  - Ресурсы освобождаются всегда

- [ ] **Обработка ошибок**
  - Retry работает
  - Таймауты обрабатываются
  - Браузер закрывается даже при ошибке

---

## 📊 Структура проекта

```
app/
├── scenarios/
│   ├── idealista.py              # ✅ Реализован согласно task.md
│   ├── idealista_selectors.py    # ✅ Селекторы из task.md
│   └── base.py                   # Базовый класс
├── services/
│   ├── browser_service.py        # ✅ Автогенерация headers
│   ├── backend_client.py         # Отправка в Go backend
│   └── browser_manager.py        # Управление concurrent браузерами
├── models/
│   ├── session.py                # Модель Session
│   ├── request.py                # CreateSessionRequest, CaptchaData
│   └── response.py               # TaskResponse
├── utils/
│   ├── captcha_detector.py       # Детекция капчи
│   ├── retries.py                # Retry decorator
│   └── logger.py                 # Loguru logger
├── api/
│   └── routes.py                 # FastAPI endpoints
├── config.py                     # Настройки из .env
└── main.py                       # Entry point
```

---

## 🔄 Что дальше (Post-MVP)

1. **Docker** - контейнеризация для деплоя
2. **PostgreSQL** - персистентное хранение задач (сейчас in-memory)
3. **Redis** - распределенная очередь задач
4. **Monitoring** - Prometheus + Grafana
5. **Новые сценарии** - Facebook, другие платформы
6. **Tests** - unit, integration, e2e

---

**ВЕРСИЯ:** 2.0 (обновлено после реализации)
**ДАТА:** 2025-11-01
**СТАТУС:** Готов к тестированию 🚀
