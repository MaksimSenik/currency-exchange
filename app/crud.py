"""
CRUD-операции для работы с БД.
Здесь только взаимодействие с базой данных, без бизнес-логики.
Бизнес-логика (конвертация) — в отдельном файле calculator.py.
"""
from decimal import Decimal
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import Currency, ExchangeRate
from app.schemas import CurrencyCreate, ExchangeRateCreate

# ========== Валюты (Currencies) ==========

def get_all_currencies(db: Session) -> List[Currency]:
    """
    Получить список всех валют.
    """
    return db.query(Currency).order_by(Currency.code).all()

def get_currency_by_code(db: Session, code: str) -> Optional[Currency]:
    """
    Найти валюту по её коду (например, USD, EUR).
    """
    # upper() — чтобы искать независимо от регистра (usd = USD)
    return db.query(Currency).filter(Currency.code == code.upper()).first()

def create_currency(db: Session, currency_data: CurrencyCreate) -> Currency:
    """
    Создать новую валюту.
    """
    # Преобразуем Pydantic-схему в SQLAlchemy-модель
    db_currency = Currency(
        code=currency_data.code.upper(),
        full_name=currency_data.full_name,
        sign=currency_data.sign
    )
    
    db.add(db_currency)
    try:
        db.commit()  # Пытаемся сохранить
        db.refresh(db_currency)  # Загружаем сгенерированный id из БД
    except IntegrityError:
        db.rollback()  # Откатываем изменения при ошибке
        raise  # Пробрасываем исключение выше (для обработки в API)
    
    return db_currency

# ========== Курсы обмена (Exchange Rates) ==========

def get_all_exchange_rates(db: Session) -> List[ExchangeRate]:
    """
    Получить список всех курсов с подгруженными связанными валютами.
    Note: joinload() — это "жадная загрузка" (eager loading).
    """
    from sqlalchemy.orm import joinedload
    
    return db.query(ExchangeRate)\
        .options(
            joinedload(ExchangeRate.base_currency),
            joinedload(ExchangeRate.target_currency)
        )\
        .all()

def get_exchange_rate_by_pair(
    db: Session, 
    base_code: str, 
    target_code: str
) -> Optional[ExchangeRate]:
    """
    Найти курс по паре валют (например, USD → EUR).
    """
    # Сначала получаем объекты валют (чтобы знать их id)
    base_currency = get_currency_by_code(db, base_code)
    target_currency = get_currency_by_code(db, target_code)
    
    # Если хоть одна валюта не найдена — возвращаем None
    if not base_currency or not target_currency:
        return None
    
    # Ищем курс по числовым id (быстрее, чем по кодам)
    return db.query(ExchangeRate).filter(
        ExchangeRate.base_currency_id == base_currency.id,
        ExchangeRate.target_currency_id == target_currency.id
    ).first()

def create_exchange_rate(
    db: Session, 
    rate_data: ExchangeRateCreate
) -> ExchangeRate:
    """
    Создать новый курс обмена.
    """
    # Находим валюты по кодам
    base_currency = get_currency_by_code(db, rate_data.base_currency_code)
    target_currency = get_currency_by_code(db, rate_data.target_currency_code)
    
    if not base_currency:
        raise ValueError(f"Валюта {rate_data.base_currency_code} не найдена")
    if not target_currency:
        raise ValueError(f"Валюта {rate_data.target_currency_code} не найдена")
    
    # Создаём курс
    db_rate = ExchangeRate(
        base_currency_id=base_currency.id,
        target_currency_id=target_currency.id,
        rate=rate_data.rate
    )
    
    db.add(db_rate)
    try:
        db.commit()
        db.refresh(db_rate)
        # Подгружаем связанные валюты для ответа
        db.refresh(db_rate, attribute_names=['base_currency', 'target_currency'])
    except IntegrityError:
        db.rollback()
        raise
    
    return db_rate

def update_exchange_rate(
    db: Session, 
    pair: str,  # например "USDEUR"
    new_rate: Decimal
) -> Optional[ExchangeRate]:
    """
    Обновить существующий курс.
    """
    # Разбираем pair на два кода: первые 3 и последние 3 символа
    if len(pair) != 6:
        raise ValueError("Pair должен быть строкой из 6 символов (например, USDEUR)")
    
    base_code = pair[:3]   # "USD"
    target_code = pair[3:]  # "EUR"
    
    # Находим курс
    rate = get_exchange_rate_by_pair(db, base_code, target_code)
    
    if rate:
        rate.rate = new_rate
        db.commit()
        db.refresh(rate)
        return rate
    return None
