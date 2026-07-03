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