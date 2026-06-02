"""
Модуль калькулятора валют.
Реализует бизнес-логику конвертации с использованием трех сценариев:
1. Прямой курс (A -> B)
2. Обратный курс (B -> A)
3. Кросс-курс через USD (A -> USD -> B)
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from app import crud
from app.models import ExchangeRate

def get_rate_and_convert(
    db: Session, 
    from_code: str, 
    to_code: str, 
    amount: Decimal
) -> Optional[Tuple[Decimal, Decimal]]:
    """
    Основная логика конвертации.
    
    Returns:
        Optional[Tuple[Decimal, Decimal]]: (курс, итоговая_сумма) или None, если курс не найден
    """
    rate = None

    # Сценарий 1: Прямой курс
    direct_rate = crud.get_exchange_rate_by_pair(db, from_code, to_code)
    if direct_rate:
        rate = direct_rate.rate
    
    # Сценарий 2: Обратный курс (если прямой не найден)
    if rate is None:
        reverse_rate = crud.get_exchange_rate_by_pair(db, to_code, from_code)
        if reverse_rate:
            # Курс A -> B = 1 / (Курс B -> A)
            rate = Decimal(1) / reverse_rate.rate

    # Сценарий 3: Кросс-курс через USD (если первые два не подошли)
    if rate is None:
        rate = _get_cross_rate_via_usd(db, from_code, to_code)

    if rate is None:
        return None

    # Расчёт итоговой суммы
    converted_amount = amount * rate
    
    # Округление: курс до 6 знаков, сумма до 2 знаков (согласно бизнес-правилам)
    return (
        rate.quantize(Decimal("1.000000"), rounding=ROUND_HALF_UP),
        converted_amount.quantize(Decimal("1.00"), rounding=ROUND_HALF_UP)
    )

def _get_cross_rate_via_usd(db: Session, from_code: str, to_code: str) -> Optional[Decimal]:
    """
    Вспомогательный метод для расчета кросс-курса через USD.
    Формула: (A -> USD) * (USD -> B)
    """
    # 1. Ищем курс A -> USD
    rate_to_usd = crud.get_exchange_rate_by_pair(db, from_code, "USD")
    # 2. Ищем курс USD -> B
    rate_from_usd = crud.get_exchange_rate_by_pair(db, "USD", to_code)

    if rate_to_usd and rate_from_usd:
        return rate_to_usd.rate * rate_from_usd.rate
    
    return None
