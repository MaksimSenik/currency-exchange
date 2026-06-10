"""
Общие фикстуры для всех тестов.

Pytest автоматически обнаруживает этот файл (conftest.py).
Содержит общие фикстуры, используемые во всех тестах проекта.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from fastapi.testclient import TestClient
from app.database import Base, get_db
from app.main import app
from app import crud
from app.schemas import CurrencyCreate, ExchangeRateCreate


# ========== Фикстура для тестовой БД ==========

@pytest.fixture(scope="function")
def db_session():
    """
    Создаёт тестовую базу данных в памяти (SQLite :memory:).
    
    Особенности:
    - Каждый тест получает ЧИСТУЮ базу данных
    - Данные НЕ пересекаются между тестами (изоляция)
    - scope="function" — новая БД создаётся для каждого тестовой функции
    
    Преимущества:
    - Быстрая работа (БД в оперативной памяти)
    - Полная изоляция тестов друг от друга
    - Не требует внешней СУБД
    """
    # Создаём движок для БД в оперативной памяти (быстро и изолированно)
    # connect_args={"check_same_thread": False} — позволяет обращаться к БД из разных потоков
    engine = create_engine(
        "sqlite:///:memory:", 
        connect_args={"check_same_thread": False}
    )
    
    # Создаём все таблицы в пустой БД
    Base.metadata.create_all(bind=engine)
    
    # Создаём фабрику сессий для работы с БД
    # autocommit=False — нужно явно вызывать commit()
    # autoflush=False — изменения не отправляются в БД автоматически
    TestingSessionLocal = sessionmaker(
        autocommit=False, 
        autoflush=False, 
        bind=engine
    )
    
    # Создаём новую сессию для теста
    db = TestingSessionLocal()
    
    try:
        yield db  # Передаём сессию в тестовую функцию
    finally:
        db.close()  # Закрываем сессию после выполнения теста


# ========== Фикстура для тестового клиента FastAPI ==========

@pytest.fixture(scope="function")
def client(db_session):
    """
    Создаёт тестовый клиент FastAPI для HTTP-запросов.
    
    Принцип работы:
    - Создаём тестовый клиент, который подключается к нашей тестовой БД
    - Подменяем зависимость get_db() на тестовую сессию
    - Это позволяет тестировать endpoints без запуска реального сервера
    
    Использование:
    - client.get("/api/currencies") — GET-запрос
    - client.post("/api/rates", json={...}) — POST-запрос с JSON
    """
    # Функция-генератор, которая возвращает тестовую сессию
    def override_get_db():
        try:
            yield db_session
        finally:
            pass  # Сессия уже закрыта в db_sessionfixture
    
    # Подменяем зависимость get_db() в приложении FastAPI
    # Теперь все endpoints будут использовать тестовую БД
    app.dependency_overrides[get_db] = override_get_db
    
    # Создаём тестовый клиент с контекстным менеджером
    with TestClient(app) as test_client:
        yield test_client
    
    # Очищаем подмену зависимости после всех тестов
    app.dependency_overrides.clear()


# ========== Вспомогательные фикстуры для заполнения тестовыми данными ==========

@pytest.fixture
def sample_currencies(db_session):
    """
    Создаёт тестовые валюты: USD, EUR, RUB.
    
    Возвращает словарь вида:
    {
        "USD": <Currency object>,
        "EUR": <Currency object>,
        "RUB": <Currency object>
    }
    
    Использование в тестах:
        currencies = sample_currencies()
        usd = currencies["USD"]  # Получаем объект валюты USD
    """
    # Список данных для создания валют
    currencies_data = [
        CurrencyCreate(
            code="USD", 
            full_name="US Dollar", 
            sign="$"
        ),
        CurrencyCreate(
            code="EUR", 
            full_name="Euro", 
            sign="€"
        ),
        CurrencyCreate(
            code="RUB", 
            full_name="Russian Ruble", 
            sign="₽"
        ),
    ]
    
    # Создаём валюты в БД и сохраняем в словарь
    currencies = {}
    for currency_data in currencies_data:
        currency = crud.create_currency(db_session, currency_data)
        currencies[currency.code] = currency
    
    return currencies


@pytest.fixture
def sample_exchange_rates(db_session, sample_currencies):
    """
    Создаёт тестовые курсы валют на основе sample_currencies.
    
    Создаёт курсы:
    - USD → EUR = 0.92
    - USD → RUB = 92.50
    
    Возвращает список объектов ExchangeRate.
    
    Note: Этот fixture зависит от sample_currencies,
    поэтому currencies создаются автоматически перед созданием курсов.
    """
    # Данные для создания курсов валют
    rates_data = [
        ExchangeRateCreate(
            base_currency_code="USD",
            target_currency_code="EUR", 
            rate=0.92
        ),
        ExchangeRateCreate(
            base_currency_code="USD",
            target_currency_code="RUB", 
            rate=92.50
        ),
    ]
    
    # Создаём курсы в БД
    rates = []
    for rate_data in rates_data:
        rate = crud.create_exchange_rate(db_session, rate_data)
        rates.append(rate)
    
    return rates