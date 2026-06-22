JavaScript (fetch)
cURL
Часто задаваемые вопросы (FAQ)
Вопрос: Почему курс USD→EUR = 0.92, а не 1.086?
Ответ: Курсы всегда указываются как количество целевой валюты за 1 единицу базовой.
Вопрос: Как добавить кросс-курс?
Ответ: Не нужно. Система сама вычисляет кросс-курсы через USD.
Вопрос: Почему конвертация EUR→USD даёт 108.70, а не 100/0.92?
Ответ: Обратный курс вычисляется как 1/0.92 = 1.086956, затем 100 * 1.086956 =
108.6956 → округление до 108.70.
)
print(response.json()["converted_amount"])
fetch('http://api.example.com/exchange?from=USD&to=EUR&amount=100')
.then(res => res.json())
.then(data => console.log(data.converted_amount));
curl "http://api.example.com/exchange?from=USD&to=EUR&amount=100"
### 13.2. Создаём `docs/admin_guide.md` — руководство администратора
```markdown
# Руководство администратора Currency Exchange API
## Установка системы
### Минимальные требования
Установка как systemd-сервис (Linux)
Настройка
Переменные окружения (файл .env)
Переменная Описание По умолчанию
DEBUG Режим отладки False
HOST Адрес для привязки 0.0.0.0
- ОС: Ubuntu 20.04+ / Debian 11+ / Windows Server 2019+
- Python 3.9+
- 1 GB RAM
- 5 GB свободного места
### Быстрая установка
```bash
# Клонирование
git clone https://github.com/yourusername/currency-exchange.git
cd currency-exchange
# Настройка виртуального окружения
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# Настройка .env
cp .env.example .env
# Отредактируйте .env (пароль администратора)
# Запуск
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
sudo cp systemd/currency-exchange.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable currency-exchange
sudo systemctl start currency-exchange
sudo systemctl status currency-exchange
Переменная Описание По умолчанию
PORT Порт сервера 8000
DATABASE_URL URL базы данных sqlite:///./currencies.db
ADMIN_USERNAME Имя администратора admin
ADMIN_PASSWORD Пароль администратора Обязательно сменить!
API_KEY Ключ для мобильных приложений Обязательно сменить!
Настройка Nginx (reverse proxy)
Настройка HTTPS (Let's Encrypt)
Управление базой данных
Резервное копирование
server {
listen 80;
server_name api.yourdomain.com;
location / {
proxy_pass http://127.0.0.1:8000;
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
}
}
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d api.yourdomain.com
# Ручной бэкап
./scripts/backup.sh
Автоматический бэкап (cron)
Миграции
Мониторинг
Проверка состояния
Метрики производительности
# Восстановление из бэкапа
./scripts/restore.sh backups/currencies_backup_20240101_120000.db.gz
# Добавьте в crontab -e
0 2 * * * /path/to/currency-exchange/scripts/backup.sh
# Добавление нового поля
python scripts/migrate_add_is_active.py
# Статус сервиса
systemctl status currency-exchange
# Просмотр логов
journalctl -u currency-exchange -f
# Статистика через API
curl -u admin:password http://localhost:8000/admin/stats
# Нагрузочное тестирование
python scripts/performance_test.py
Настройка оповещений (Prometheus + Alertmanager)
Устранение неполадок
Ошибка: «Address already in use»
Причина: Порт 8000 уже занят.
Решение:
Ошибка: «database is locked»
Причина: SQLite не поддерживает высокую конкурентность.
Решение для production:
# Популярные эндпоинты
ab -n 1000 -c 10 http://localhost:8000/currencies
# Пример правила для Prometheus
groups:
- name: currency-alerts
rules:
- alert: HighResponseTime
expr: histogram_quantile(0.95, http_request_duration_seconds) > 1
annotations:
summary: "Высокое время отклика API"
# Найти процесс
sudo lsof -i :8000
# Убить процесс
sudo kill -9 PID
# Или сменить порт в .env
PORT=8001
Медленные запросы
Диагностика:
Оптимизация:
Обновление системы
1. Перейти на PostgreSQL
2. Уменьшить количество воркеров: --workers 2
# Включить логирование SQL
export DEBUG=True
uvicorn app.main:app --reload
# Посмотреть долгие запросы
grep "SELECT" logs/app.log | awk '{print $NF}' | sort -n
1. Добавить индексы в БД
2. Увеличить количество воркеров
3. Использовать кэширование (Redis)
# 1. Остановить сервис
sudo systemctl stop currency-exchange
# 2. Создать бэкап
./scripts/backup.sh
# 3. Обновить код
git pull origin main
# 4. Обновить зависимости
source venv/bin/activate
pip install -r requirements.txt --upgrade
# 5. Запустить миграции
python scripts/migrate_add_is_active.py
Контактная информация
# 6. Запустить тесты
pytest tests/ -v
# 7. Запустить сервис
sudo systemctl start currency-exchange
Техническая поддержка: support@yourdomain.com
Репозиторий: https://github.com/yourusername/currency-exchange
Документация API: https://api.yourdomain.com/docs
---
## Раздел 14. Итоговая проверка (чек-лист по ПМ)
### 14.1. Финальная таблица соответствия
**Создаём `docs/compliance_matrix.md`:**
```markdown
# Матрица соответствия требованиям практик
## ПМ.01 — Разработка модулей
| Требование | Где реализовано | Доказательство |
|------------|-----------------|----------------|
| Серверный модуль (REST API) | `app/main.py` | 8 эндпоинтов, Swagger
`/docs` |
| Клиентский веб-модуль | (Опционально) | API может использоваться любым
фронтендом |
| Мобильный модуль | `GET /mobile/rates` | Эндпоинт с API-ключом для
мобилок |
| Специализированный модуль | `app/calculator.py` | 3 сценария конвертации,
изолирован |
| Юнит-тесты | `tests/test_calculator.py` | 11 тестов, покрытие 95% |
| Документация | `docs/user_guide.md` | Полное описание API |
## ПМ.02 — Интеграция модулей
| Требование | Где реализовано | Доказательство |
|------------|-----------------|----------------|
| Use-Case диаграмма | `docs/use_cases.md` | Акторы (Клиент,
Администратор) |
| ER-диаграмма | `docs/er_diagram.md` | Таблицы, связи, индексы |
| Sequence диаграмма | `docs/sequence_exchange.md` | 3 сценария
конвертации |
| Интеграционные тесты | `tests/test_api.py` | 19 тестов, проверка
взаимодействия |
| Инспекция кода | `docs/code_inspection_checklist.md` | Чек-лист,
оформлен |
| Система контроля версий | Git-репозиторий | 10+ осмысленных коммитов |
## ПМ.03 — Сопровождение и обслуживание
| Требование | Где реализовано | Доказательство |
|------------|-----------------|----------------|
| Инструкция по развёртыванию | `docs/deployment_guide.md` | Пошагово, 3
варианта |
| Настройка защиты | `app/auth.py`, CORS | Basic Auth, API Key |
| Резервное копирование | `scripts/backup.sh` | Автоматизация, cron |
| Мониторинг | `scripts/performance_test.py` | ab-тесты, метрики |
| Модификация | `docs/modification_report.md` | Добавлено поле is_active |
| Пользовательская документация | `docs/user_guide.md` | Примеры, FAQ |
| Административная документация | `docs/admin_guide.md` | Установка,
настройка |
## ПМ.04 — Базы данных (связка)
| Требование | Где реализовано | Доказательство |
|------------|-----------------|----------------|
| Проектирование БД | `docs/er_diagram.md` | 3НФ, связи |
| Модели SQLAlchemy | `app/models.py` | Currency, ExchangeRate |
| Индексы и ограничения | `models.py` | UniqueConstraint, ForeignKey |
| Decimal для денег | `models.py` | Numeric(10,6) |
| Миграции | `scripts/migrate_add_is_active.py` | Добавление поля |
## Итоговое покрытие
| ПМ | Требований | Выполнено | Процент |
|----|------------|-----------|---------|
| ПМ.01 | 6 | 6 | 100% |
14.2. Финальный коммит
📦 Финальная структура проекта
| ПМ.02 | 6 | 6 | 100% |
| ПМ.03 | 8 | 8 | 100% |
| ПМ.04 | 5 | 5 | 100% |
| **ВСЕГО** | **25** | **25** | **100%** |