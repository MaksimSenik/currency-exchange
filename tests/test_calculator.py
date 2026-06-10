"""
Модульные тесты для калькулятора конвертации валют.
Проверяем все 3 сценария расчёта курса.
"""
from decimal import Decimal
import pytest
from app import calculator
from app.schemas import CurrencyCreate, ExchangeRateCreate


class TestCalculatorDirectRate:
    """Тесты прямого курса (когда в БД есть FROM→TO)"""
    
    def test_direct_rate_conversion(self, db_session, sample_currencies):
        """
        Сценарий 1: Прямой курс.
        Есть курс USD→EUR = 0.92.
        Конвертируем 100 USD → должно получиться 92 EUR.
        """
        from app import crud
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.92')
            )
        )
        
        # Выполняем конвертацию
        rate, result = calculator.get_rate_and_convert(
            db_session,
            from_code="USD",
            to_code="EUR",
            amount=Decimal('100')
        )
        
        assert result == Decimal('92.00')

    def test_direct_rate_with_high_precision(self, db_session, sample_currencies):
        """
        Курс с высокой точностью (6 знаков).
        100 USD * 0.921234 = 92.1234 → округляется до 92.12
        """
        from app import crud
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.921234')
            )
        )
        
        rate, result = calculator.get_rate_and_convert(
            db_session, "USD", "EUR", Decimal('100')
        )
        
        assert result == Decimal('92.12')


class TestCalculatorReverseRate:
    """Тесты обратного курса (когда есть TO→FROM, но нет FROM→TO)"""
    
    def test_reverse_rate_conversion(self, db_session, sample_currencies):
        """
        Сценарий 2: Обратный курс.
        Конвертируем EUR → USD через обратный курс USD → EUR = 0.92.
        """
        from app import crud
        
        db_session.query(crud.ExchangeRate).delete()
        
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.92')
            )
        )
        
        rate, result = calculator.get_rate_and_convert(
            db_session, "EUR", "USD", Decimal('100')
        )
        
        # Обратный курс: 1 / 0.92 = 1.086956
        # 100 EUR * 1.086956 = 108.6956 → 108.70
        assert result == Decimal('108.70')


class TestCalculatorCrossRate:
    """Тесты кросс-курса через USD"""
    
    def test_cross_rate_via_usd(self, db_session, sample_currencies):
        """
        Сценарий 3: Кросс-курс через USD.
        """
        from app import crud
        
        db_session.query(crud.ExchangeRate).delete()
        
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.92')
            )
        )
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="RUB", 
                rate=Decimal('92.50')
            )
        )
        
        rate, result = calculator.get_rate_and_convert(
            db_session, "EUR", "RUB", Decimal('100')
        )
        
        expected = Decimal('10054.35')
        assert result == expected

    def test_cross_rate_missing_usd_link(self, db_session, sample_currencies):
        """
        Если нет связи с USD — возвращает None.
        """
        from app import crud
        
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.92')
            )
        )
        
        result = calculator.get_rate_and_convert(
            db_session, "EUR", "RUB", Decimal('100')
        )
        
        assert result is None


class TestCalculatorEdgeCases:
    """Пограничные случаи и обработка ошибок"""
    
    def test_negative_amount(self, db_session, sample_currencies):
        """
        Отрицательная сумма — возвращает None (нет курса для отрицательных сумм).
        """
        result = calculator.get_rate_and_convert(
            db_session, "USD", "EUR", Decimal('-100')
        )
        
        assert result is None

    def test_zero_amount(self, db_session, sample_currencies):
        """
        Нулевая сумма.
        """
        rate, result = calculator.get_rate_and_convert(
            db_session, "USD", "EUR", Decimal('0')
        )
        
        assert result == Decimal('0.00')

    def test_same_currency(self, db_session, sample_currencies):
        """
        Если валюты одинаковы.
        """
        rate, result = calculator.get_rate_and_convert(
            db_session, "USD", "USD", Decimal('100')
        )
        
        assert result == Decimal('100.00')

    def test_currency_not_found(self, db_session):
        """
        Если валюта не существует — возвращает None.
        """
        result = calculator.get_rate_and_convert(
            db_session, "XXX", "USD", Decimal('100')
        )
        
        assert result is None

    def test_no_rate_available(self, db_session, sample_currencies):
        """
        Если нет курса — возвращает None.
        """
        result = calculator.get_rate_and_convert(
            db_session, "USD", "EUR", Decimal('100')
        )
        
        assert result is None

    def test_decimal_rounding(self, db_session, sample_currencies):
        """
        Проверяем банковское округление до 2 знаков.
        """
        from app import crud
        
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.9255')
            )
        )
        
        rate, result = calculator.get_rate_and_convert(
            db_session, "USD", "EUR", Decimal('100')
        )
        
        assert result == Decimal('92.55')
        
        db_session.query(crud.ExchangeRate).delete()
        crud.create_exchange_rate(
            db_session,
            ExchangeRateCreate(
                base_currency_code="USD",
                target_currency_code="EUR", 
                rate=Decimal('0.92555')
            )
        )
        
        rate, result = calculator.get_rate_and_convert(
            db_session, "USD", "EUR", Decimal('100')
        )
        
        assert result == Decimal('92.56')