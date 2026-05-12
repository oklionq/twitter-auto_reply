# Структура проекта X Reply Agent

## Корневая директория

```
x-reply-agent/
├── .env                    # Конфигурация (не коммитить!)
├── .env.example            # Шаблон конфигурации
├── .gitignore              # Git ignore правила
├── README.md               # Основная документация
├── requirements.txt        # Python зависимости
├── setup.bat               # Скрипт установки
├── start.bat               # Скрипт запуска
├── data/                   # Данные приложения
├── docs/                   # Документация
├── logs/                   # Логи
├── src/                    # Исходный код
└── tests/                  # Тесты
```

## Исходный код (src/)

### src/ai/
- `openai_client.py` - Клиент OpenAI для генерации ответов

### src/bot/
- `telegram_bot.py` - Telegram бот с UI и обработчиками команд

### src/core/
- `browser.py` - Базовая конфигурация браузера
- `interaction_engine.py` - Логика взаимодействия (Like/RT/Reply)

### src/database/
- `database.py` - SQLite база данных и операции

### src/filters/
- `filters.py` - Базовые фильтры твитов
- `advanced_filters.py` - Продвинутые фильтры (анти-бейт)

### src/scrapers/
- `playwright_feed_scraper.py` - Скрапер ленты Twitter через Playwright
- `twitter_monitor.py` - Фоновый мониторинг Twitter
- `stealth_browser.py` - Stealth конфигурация браузера

### src/utils/
- `config.py` - Управление конфигурацией
- `utils.py` - Утилиты (RateLimiter, ErrorHandler, SessionManager)
- `import_cookies.py` - Импорт cookies
- `manual_login.py` - Ручной логин

### src/main.py
Точка входа приложения

## Документация (docs/)

### docs/guides/
- `USER_GUIDE.md` - Руководство пользователя
- `QUICK_START_GUIDE.md` - Быстрый старт
- `IMPLEMENTATION_GUIDE_V2.md` - Руководство по внедрению

### docs/reports/
- `AUDIT_REPORT.md` - Отчет аудита
- `SYSTEM_AUDIT_REPORT.md` - Системный аудит
- `CRITICAL_AUDIT_NAVIGATION_ADS.md` - Критический аудит навигации и рекламы

### docs/archive/
Архивные документы (deployment notes, upgrade notes, etc.)

### docs/
- `README.md` - Старая документация (для справки)
- `ALPHA_VOICE_SYSTEM_PROMPT_V2.md` - Системный промпт V2
- `FINAL_SYSTEM_PROMPT.md` - Финальный системный промпт
- `NEW_SYSTEM_PROMPT.md` - Новый системный промпт
- `anti_ai_guidelines.md` - Гайдлайны анти-AI детекции

## Тесты (tests/)

- `test_openai.py` - Тесты OpenAI интеграции
- `test_stealth_and_filters.py` - Тесты stealth браузера и фильтров
- `test_styles.py` - Тесты стилей ответов
- `test_twitter.py` - Тесты Twitter клиента

## Данные (data/)

- `bot.db` - SQLite база данных
- `bot.log` - Логи приложения
- `browser_session/` - Сессия браузера (cookies)
- `playwright_session.json` - Playwright сессия

## Логи (logs/)

Директория для логов приложения (пустая по умолчанию)
