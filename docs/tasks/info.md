# Сервис эмулятор браузера на базе camoufox python

## Цель

Создание пользовательских сессий для веб-сервисов

## Логика работы

### Idealista

1. Получаем прокси + хедеры + имя сервиса
2. Запускаем браузер переходим на главную страницу сервиса из константы (пока что)
3. Имулируем действия пользователя в течении короткого времени, вводим любой город испании из массива констант, кликаем, переходим к странице поиска и открываем первый попавшийся объект.
4. На всех этапах отлавливаем капчу
5. Если капчи небыло -> Забираем куки, хедеры и отправляем по http другому сервису (бекенд) готовую сессию в формате:

// Session сессия
type Session struct {
ID uint64 `json:"id"`
SessionType SessionType `json:"session_type"`
Platform Platform `json:"platform"`
Proxy Proxy `json:"proxy"`
Headers map[string]string `json:"headers"`
Cookies map[string]string `json:"cookies"`
Status Status `json:"status"`
IsActive bool `json:"is_active"`
CreatedAt time.Time `json:"created_at"`
UpdatedAt time.Time `json:"updated_at"`
}

// SessionType тип сессии
// @Description Тип сессии
// @Enum ips_session,residential_session,none
type SessionType string

const (
SessionTypeIPSSession SessionType = "ips_session"
SessionTypeResidentialSession SessionType = "residential_session"
SessionTypeNone SessionType = "none"
)

// Proxy прокси
type Proxy struct {
ID uint64 `json:"id"`
Type ProxyType `json:"type"`
IP string `json:"ip"`
Port uint16 `json:"port"`
UserName string `json:"user_name"`
Password string `json:"password"`
IsActive bool `json:"is_active"`
Expired time.Time `json:"expired"`
CreatedAt time.Time `json:"created_at"`
UpdatedAt time.Time `json:"updated_at"`
}

// ProxyType тип прокси
// @Description Тип прокси
// @Enum ips,resident
type ProxyType string

const (
ProxyTypeIPs ProxyType = "ips"
ProxyTypeResidential ProxyType = "residential"
)

6. Если была капча, то берём берём хедеры + куки и хтмл, ссылку и отправляем в бекенд /session/solve-captcha пост запросом

## Инфо

- Архитектура должна позволять добавлять новые сценарии и новые сервисы
  -- Например:
  Создание аккаунта в фейсбук
  Создание аккаунта в idealista
  Генерация сессии в ...
- Браузеры не должны конфликтовать между собой. Должен быть лимит для открытых браузеров, что бы не завис сервис, но в целом каждая цепочка логики должна быть асинхронна и/или параллельна

http - FastHttp
Пока что не добавляем бд, редис и тд. Делаем mvp
