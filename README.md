# X Reply Agent

Автоматизированный агент для мониторинга и ответов в Twitter/X с использованием AI.

## Быстрый старт

1. Установите зависимости:
```bash
setup.bat
```

2. Настройте `.env` файл (используйте `.env.example` как шаблон)

3. Запустите бота:
```bash
start.bat
```

## Структура проекта

```
x-reply-agent/
├── src/                    # Исходный код
│   ├── ai/                # AI модули (OpenAI клиент)
│   ├── bot/               # Telegram бот
│   ├── core/              # Основная логика (browser, interaction engine)
│   ├── database/          # База данных
│   ├── filters/           # Фильтры контента
│   ├── scrapers/          # Скраперы (Playwright, Twitter monitor)
│   ├── utils/             # Утилиты и конфигурация
│   └── main.py            # Точка входа
├── docs/                  # Документация
│   ├── guides/            # Руководства пользователя
│   ├── reports/           # Отчеты и аудиты
│   └── archive/           # Архивные документы
├── tests/                 # Тесты
├── data/                  # Данные (БД, сессии, логи)
└── logs/                  # Логи приложения
```

## Документация

- [Руководство пользователя](docs/guides/USER_GUIDE.md)
- [Быстрый старт](docs/guides/QUICK_START_GUIDE.md)
- [Руководство по внедрению](docs/guides/IMPLEMENTATION_GUIDE_V2.md)

## Требования

- Python 3.8+
- Playwright
- OpenAI API ключ
- Telegram Bot Token
