"""
Модуль калькулятора валют.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app import crud


def get_rate_and_convert(
    db: Session, from_code: str, to_code: str, amount: Decimal
) -> Optional[Tuple[Decimal, Decimal]]:
    """
    Основная логика конвертации.
    """
    # Проверяем, что сумма положительная (0 - не положительная!)
    if amount < 0:
        return None

    # Если сумма = 0 - возвращаем 0
    if amount == 0:
        return (Decimal("0.000000"), Decimal("0.00"))

    # Если валюты одинаковы — возвращаем курс 1:1
    if from_code == to_code:
        return (
            Decimal("1.000000"),
            amount.quantize(Decimal("1.00"), rounding=ROUND_HALF_UP),
        )

    # Проверяем, что валюты существуют
    from_currency = crud.get_currency_by_code(db, from_code)
    to_currency = crud.get_currency_by_code(db, to_code)

    if not from_currency or not to_currency:
        return None

    rate: Optional[Decimal] = None

    # Сценарий 1: Прямой курс (FROM → TO)
    direct_rate = crud.get_exchange_rate_by_pair(db, from_code, to_code)
    if direct_rate:
        rate = direct_rate.rate  # type: ignore

    # Сценарий 2: Обратный курс (если прямой не найден)
    if rate is None:
        reverse_rate = crud.get_exchange_rate_by_pair(db, to_code, from_code)
        if reverse_rate:
            rate = Decimal(1) / reverse_rate.rate  # type: ignore

    # Сценарий 3: Кросс-курс через USD
    if rate is None:
        rate = _get_cross_rate_via_usd(db, from_code, to_code)

    # Если курс не найден — возвращаем None
    if rate is None:
        return None

    # Расчёт итоговой суммы
    converted_amount = amount * rate

    # Округление: курс до 6 знаков, сумма до 2 знаков
    return (
        rate.quantize(Decimal("1.000000"), rounding=ROUND_HALF_UP),
        converted_amount.quantize(Decimal("1.00"), rounding=ROUND_HALF_UP),
    )


def _get_cross_rate_via_usd(
    db: Session, from_code: str, to_code: str
) -> Optional[Decimal]:
    """
    Расчёт кросс-курса через USD.
    """
    # Ищем курс A -> USD (прямой)
    rate_obj = crud.get_exchange_rate_by_pair(db, from_code, "USD")
    rate_to_usd: Optional[Decimal] = None

    if rate_obj:
        rate_to_usd = rate_obj.rate  # type: ignore
    else:
        # Пробуем обратный (USD -> A)
        rev_rate = crud.get_exchange_rate_by_pair(db, "USD", from_code)
        if rev_rate:
            rate_to_usd = Decimal(1) / rev_rate.rate  # type: ignore

    # Ищем курс USD -> B (прямой)
    rate_obj = crud.get_exchange_rate_by_pair(db, "USD", to_code)
    rate_from_usd: Optional[Decimal] = None

    if rate_obj:
        rate_from_usd = rate_obj.rate  # type: ignore
    else:
        # Пробуем обратный (B -> USD)
        rev_rate = crud.get_exchange_rate_by_pair(db, to_code, "USD")
        if rev_rate:
            rate_from_usd = Decimal(1) / rev_rate.rate  # type: ignore

    if rate_to_usd and rate_from_usd:
        result: Decimal = rate_to_usd * rate_from_usd
        return result

    return None
