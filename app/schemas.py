from pydantic import BaseModel, ConfigDict, Field, field_validator
from decimal import Decimal
from typing import Optional

# ========== Схемы для Валют (Currency) ==========

class CurrencyBase(BaseModel):
    # Ограничиваем код ровно 3 символами (например, USD)
    code: str = Field(..., min_length=3, max_length=3, description="ISO код валюты")
    full_name: str = Field(..., min_length=3, max_length=100)
    sign: str = Field(..., min_length=1, max_length=10)

class CurrencyCreate(CurrencyBase):
    """Используется при создании (POST /currencies)"""
    pass

class CurrencyResponse(CurrencyBase):
    """Используется для ответа сервера"""
    id: int
    
    # Позволяет Pydantic работать с моделями SQLAlchemy
    model_config = ConfigDict(from_attributes=True)

# ========== Схемы для Курсов (Exchange Rate) ==========

class ExchangeRateCreate(BaseModel):
    """Схема для создания нового курса"""
    base_currency_code: str = Field(..., min_length=3, max_length=3)
    target_currency_code: str = Field(..., min_length=3, max_length=3)
    rate: Decimal = Field(..., gt=0, decimal_places=6)

    @field_validator('base_currency_code', 'target_currency_code')
    @classmethod
    def codes_must_be_uppercase(cls, v: str) -> str:
        return v.upper()

class ExchangeRateUpdate(BaseModel):
    """Для изменения курса (PATCH)"""
    rate: Decimal = Field(..., gt=0)

class ExchangeRateResponse(BaseModel):
    id: int
    base_currency: CurrencyResponse
    target_currency: CurrencyResponse
    rate: Decimal
    
    model_config = ConfigDict(from_attributes=True)

# ========== Схема для расчета (Exchange) ==========

class ExchangeResponse(BaseModel):
    """Финальный ответ калькулятора"""
    base_currency: CurrencyResponse
    target_currency: CurrencyResponse
    rate: Decimal
    amount: Decimal
    converted_amount: Decimal

    model_config = ConfigDict(from_attributes=True)
