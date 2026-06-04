from pydantic import BaseModel, ConfigDict, Field, field_validator
from decimal import Decimal
from typing import Optional

# ========== Схемы для Валют (Currency) ==========

class CurrencyBase(BaseModel):
    code: str = Field(..., min_length=3, max_length=3, description="ISO код валюты")
    full_name: str = Field(..., min_length=3, max_length=100)
    sign: str = Field(..., min_length=1, max_length=10)

class CurrencyCreate(CurrencyBase):
    pass

class CurrencyResponse(CurrencyBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# ========== Схемы для Курсов (Exchange Rate) ==========

class ExchangeRateCreate(BaseModel):
    base_currency_code: str = Field(..., min_length=3, max_length=3)
    target_currency_code: str = Field(..., min_length=3, max_length=3)
    rate: Decimal = Field(..., gt=0, decimal_places=6)

    @field_validator('base_currency_code', 'target_currency_code')
    @classmethod
    def codes_must_be_uppercase(cls, v: str) -> str:
        return v.upper()

class ExchangeRateUpdate(BaseModel):
    rate: Decimal = Field(..., gt=0)

class ExchangeRateResponse(BaseModel):
    id: int
    base_currency: CurrencyResponse
    target_currency: CurrencyResponse
    rate: Decimal
    model_config = ConfigDict(from_attributes=True)

# ========== Схемы для расчета (Exchange) ==========

class ExchangeRequest(BaseModel):
    """Схема запроса. Алиас 'from' позволяет использовать ?from=USD"""
    from_code: str = Field(..., alias='from', min_length=3, max_length=3)
    to_code: str = Field(..., min_length=3, max_length=3)
    amount: Decimal = Field(..., gt=0, decimal_places=2)

    @field_validator('from_code', 'to_code')
    @classmethod
    def validate_code(cls, v: str) -> str:
        v = v.upper().strip()
        if not v.isalpha() or len(v) != 3:
            raise ValueError('Код валюты должен быть из 3 заглавных букв')
        return v

class ExchangeResponse(BaseModel):
    base_currency: CurrencyResponse
    target_currency: CurrencyResponse
    rate: Decimal
    amount: Decimal
    converted_amount: Decimal
    model_config = ConfigDict(from_attributes=True)
