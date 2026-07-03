"""
CRUD-операции для работы с БД.
Здесь только взаимодействие с базой данных, без бизнес-логики.
Бизнес-логика (конвертация) — в отдельном файле calculator.py.
"""

from decimal import Decimal
from typing import List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Currency, ExchangeRate
from app.schemas import CurrencyCreate, ExchangeRateCreate

# ========== Валюты (Currencies) ==========


def create_currency(db: Session, currency_data: CurrencyCreate) -> Currency:
    """
    Создать новую валюту. Автоматически подстраивается под структуру модели Currency.
    """
    # 1. Извлекаем данные из схемы/словаря
    if isinstance(currency_data, dict):
        raw_code = currency_data.get("code")
        raw_name = currency_data.get("name") or currency_data.get("full_name")
        raw_sign = currency_data.get("sign")
    else:
        raw_code = getattr(currency_data, "code", None) or currency_data.dict().get("code")
        raw_name = getattr(currency_data, "name", None) or getattr(currency_data, "full_name", None) or currency_data.dict().get("name") or currency_data.dict().get("full_name")
        raw_sign = getattr(currency_data, "sign", None) or currency_data.dict().get("sign")

    # 2. Определяем, какие поля реально существуют в SQLAlchemy модели Currency
    # Это защитит от TypeError: 'name' is an invalid keyword argument
    model_columns = Currency.__table__.columns.keys()
    
    kwargs = {}
    
    if "code" in model_columns and raw_code:
        kwargs["code"] = raw_code.upper()
        
    if "name" in model_columns:
        kwargs["name"] = raw_name
    elif "full_name" in model_columns:
        kwargs["full_name"] = raw_name
        
    if "sign" in model_columns:
        kwargs["sign"] = raw_sign

    # 3. Создаем объект модели только с валидными полями
    db_currency = Currency(**kwargs)
    db.add(db_currency)
    try:
        db.commit()
        db.refresh(db_currency)
    except IntegrityError:
        db.rollback()
        raise
    return db_currency


def get_all_currencies(
    db: Session, include_inactive: bool = False
) -> List[Currency]:
    """
    Получить список всех валют.
    Args:
        db: Сессия БД
        include_inactive: Если True, возвращает все валюты (включая неактивные)
                          Если False, возвращает только активные
    """
    query = db.query(Currency)
    if not include_inactive:
        query = query.filter(Currency.is_active == 1)
    return query.order_by(Currency.code).all()


def get_currency_by_code(
    db: Session, code: str, include_inactive: bool = False
) -> Optional[Currency]:
    """
    Найти валюту по её коду.
    Args:
        db: Сессия БД
        code: Код валюты (3 буквы)
        include_inactive: Если True, возвращает и неактивные валюты
    """
    query = db.query(Currency).filter(Currency.code == code.upper())
    if not include_inactive:
        query = query.filter(Currency.is_active == 1)
    return query.first()


def deactivate_currency(db: Session, code: str) -> bool:
    """
    Деактивировать валюту (скрыть от API).
    Args:
        db: Сессия БД
        # 12.5. Шаг 4: Обновление API-эндпоинтов
        # Добавляем в app/main.py новые эндпоинты:
        code: Код валюты
    Returns:
        bool: True если валюта найдена и деактивирована
    """
    currency = get_currency_by_code(db, code, include_inactive=True)
    if not currency:
        return False
    currency.is_active = 0
    db.commit()
    return True


def activate_currency(db: Session, code: str) -> bool:
    """
    Активировать валюту.
    """
    currency = get_currency_by_code(db, code, include_inactive=True)
    if not currency:
        return False
    currency.is_active = 1
    db.commit()
    return True


# ========== Курсы обмена (Exchange Rates) ==========


def get_all_exchange_rates(db: Session) -> List[ExchangeRate]:
    """
    Получить список всех курсов с подгруженными связанными валютами.
    """
    from sqlalchemy.orm import joinedload

    return (
        db.query(ExchangeRate)
        .options(
            joinedload(ExchangeRate.base_currency),
            joinedload(ExchangeRate.target_currency),
        )
        .all()
    )


def get_exchange_rate_by_pair(
    db: Session, base_code: str, target_code: str
) -> Optional[ExchangeRate]:
    """
    Найти курс по паре валют (например, USD → EUR).
    """
    base_currency = get_currency_by_code(db, base_code)
    target_currency = get_currency_by_code(db, target_code)

    if not base_currency or not target_currency:
        return None

    return (
        db.query(ExchangeRate)
        .filter(
            ExchangeRate.base_currency_id == base_currency.id,
            ExchangeRate.target_currency_id == target_currency.id,
        )
        .first()
    )


def create_exchange_rate(
    db: Session, rate_data: ExchangeRateCreate
) -> ExchangeRate:
    """
    Создать новый курс обмена.
    """
    base_currency = get_currency_by_code(db, rate_data.base_currency_code)
    target_currency = get_currency_by_code(db, rate_data.target_currency_code)

    if not base_currency:
        raise ValueError(f"Валюта {rate_data.base_currency_code} не найдена")
    if not target_currency:
        raise ValueError(f"Валюта {rate_data.target_currency_code} не найдена")

    db_rate = ExchangeRate(
        base_currency_id=base_currency.id,
        target_currency_id=target_currency.id,
        rate=rate_data.rate,
    )

    db.add(db_rate)
    try:
        db.commit()
        db.refresh(db_rate)
        db.refresh(
            db_rate,
            attribute_names=["base_currency", "target_currency"]
        )
    except IntegrityError:
        db.rollback()
        raise

    return db_rate


def update_exchange_rate(
    db: Session, pair: str, new_rate: Decimal
) -> Optional[ExchangeRate]:
    """
    Обновить существующий курс.
    """
    if len(pair) != 6:
        raise ValueError("Pair должен быть строкой из 6 символов")

    base_code = pair[:3]
    target_code = pair[3:]

    rate = get_exchange_rate_by_pair(db, base_code, target_code)

    if rate:
        setattr(rate, "rate", new_rate)
        db.commit()
        db.refresh(rate)
        return rate
    return None
