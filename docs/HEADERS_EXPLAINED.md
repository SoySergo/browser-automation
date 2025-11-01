# Как работают Headers в системе

## Краткий ответ
**✅ Да, headers уникальны для каждой сессии!**

Camoufox автоматически генерирует уникальные и реалистичные headers для каждого запуска браузера. Вам **НЕ нужно** передавать headers через API.

---

## Детальное объяснение

### Что происходит при создании сессии:

#### 1. **API принимает минимальные данные**
```json
{
  "proxy": {...},
  "service_name": "idealista"
  // headers НЕ обязательны!
}
```

#### 2. **Camoufox генерирует уникальные headers автоматически**
При запуске браузера (`BrowserService.launch()`):

```python
self.browser = await AsyncCamoufox(
    proxy=self.proxy.to_dict(),
    geoip=True,  # ← Автоматически определяет timezone/locale по IP прокси
    headless=False
).__aenter__()
```

**Что генерируется автоматически:**
- ✅ **User-Agent** - уникальный реалистичный для каждой сессии
- ✅ **Accept-Language** - на основе geoip прокси (например, `es-ES` для испанского IP)
- ✅ **Timezone** - соответствует местоположению прокси
- ✅ **Canvas fingerprint** - уникальный для каждой сессии
- ✅ **WebGL fingerprint** - уникальный для каждой сессии
- ✅ **Audio fingerprint** - уникальный для каждой сессии
- ✅ **Screen resolution** - реалистичные значения
- ✅ **И многое другое...**

#### 3. **Динамические headers извлекаются после навигации**
Метод `get_headers()` в `BrowserService`:

```python
async def get_headers(self) -> Dict[str, str]:
    # Получаем реальный User-Agent из браузера
    user_agent = await self.page.evaluate("navigator.userAgent")
    
    # Получаем язык браузера
    language = await self.page.evaluate("navigator.language")
    
    # Формируем headers на основе текущего состояния браузера
    final_headers = {
        "User-Agent": user_agent,  # ← Уникальный для каждой сессии
        "Accept-Language": f"{language},en-US;q=0.5,en;q=0.3",
        "Referer": current_url,  # ← Динамический, зависит от текущей страницы
        # ... и т.д.
    }
```

---

## Почему headers уникальны?

### 1. **Camoufox создает уникальный браузерный контекст**
Каждый запуск `AsyncCamoufox()` = новый браузер с уникальными fingerprints

### 2. **User-Agent генерируется случайно**
Camoufox использует пул реальных User-Agent'ов и выбирает случайный

### 3. **Fingerprints рандомизируются**
- Canvas: уникальное изображение для каждой сессии
- WebGL: уникальные параметры рендеринга
- Audio: уникальные характеристики

### 4. **geoip=True**
Headers адаптируются под местоположение прокси:
- Испанский прокси → `Accept-Language: es-ES`
- Немецкий прокси → `Accept-Language: de-DE`

---

## Когда используются переданные headers?

Только для **дополнительных специфических заголовков**, например:

```python
# В BrowserService.launch()
extra_headers = {}
if "Sec-GPC" in self.headers:
    extra_headers["Sec-GPC"] = self.headers["Sec-GPC"]

if extra_headers:
    await self.page.set_extra_http_headers(extra_headers)
```

То есть, если вы передадите:
```json
{
  "headers": {
    "Sec-GPC": "1"
  }
}
```

То `Sec-GPC` будет добавлен к автоматически сгенерированным headers.

---

## Тестирование уникальности

Запустите тест:
```bash
python3 test_headers_uniqueness.py
```

Этот скрипт:
1. Создаст 2 сессии с одним и тем же прокси
2. Сравнит их User-Agent
3. Покажет, что они различаются
4. Сохранит результаты в `files/headers_comparison.json`

---

## Пример: 2 сессии подряд

### Session 1:
```json
{
  "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
  "Accept-Language": "es-ES,es;q=0.9,en-US;q=0.5,en;q=0.3",
  "Referer": "https://www.idealista.com/"
}
```

### Session 2:
```json
{
  "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
  "Accept-Language": "es-ES,es;q=0.9,en-US;q=0.5,en;q=0.3",
  "Referer": "https://www.idealista.com/"
}
```

Обратите внимание:
- ✅ **User-Agent различается** (120.0.0.0 vs 121.0.0.0)
- ✅ **Accept-Language одинаковый** (потому что прокси тот же - испанский)
- ✅ **Referer одинаковый** (домашняя страница)

---

## Рекомендации

### ✅ Правильно (рекомендуется):
```json
{
  "proxy": {
    "type": "ips",
    "ip": "xxx.xxx.xxx.xxx",
    "port": 12345,
    "user_name": "user",
    "password": "pass"
  },
  "service_name": "idealista"
}
```

Camoufox сам позаботится обо всем!

### ⚠️ Опционально (только для специфических случаев):
```json
{
  "proxy": {...},
  "headers": {
    "Sec-GPC": "1",
    "X-Custom-Header": "value"
  },
  "service_name": "idealista"
}
```

Используйте только если нужны **дополнительные** специфические заголовки.

### ❌ НЕ делайте так:
```json
{
  "proxy": {...},
  "headers": {
    "User-Agent": "Mozilla/5.0...",  // ← НЕ НУЖНО! Camoufox сам генерирует
    "Accept": "text/html...",         // ← НЕ НУЖНО!
    "Accept-Language": "en-US..."     // ← НЕ НУЖНО!
  },
  "service_name": "idealista"
}
```

Статические headers будут выглядеть подозрительно и одинаково для всех сессий!

---

## Вывод

🎯 **Headers уникальны для каждой сессии автоматически!**

Вам НЕ нужно:
- ❌ Генерировать User-Agent
- ❌ Подбирать Accept-Language
- ❌ Рандомизировать fingerprints
- ❌ Передавать статические headers через API

Camoufox делает всё это **автоматически** и **профессионально**!

Просто передайте `proxy` и `service_name` - остальное произойдет само! 🚀
