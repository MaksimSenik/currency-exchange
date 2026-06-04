"""
Главный файл приложения.
Здесь определены все маршруты API и логика запуска.
"""
from contextlib import asynccontextmanager
from typing import List
from decimal import Decimal
from typing import Annotated

from fastapi import Query
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud, models, schemas, calculator
from app.database import engine, Base, get_db
from app.config import config

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Выполняется при старте и остановке приложения."""
    print("🚀 Запуск приложения...")
    # Создаём таблицы в БД, если их ещё нет
    Base.metadata.create_all(bind=engine)
    print("✅ Таблицы готовы")
    yield
    print("🛑 Остановка приложения...")

app = FastAPI(
    title="Currency Exchange API",
    description="Бэкенд для системы обмена валют (ПМ.01-ПМ.04)",
    version="1.0.0",
    lifespan=lifespan
)

# ========== МАРШРУТЫ: ВАЛЮТЫ ==========

@app.get("/currencies", response_model=List[schemas.CurrencyResponse], tags=["Currencies"])
def read_currencies(db: Session = Depends(get_db)):
    """Получить список всех доступных валют."""
    return crud.get_all_currencies(db)

@app.get("/currency/{code}", response_model=schemas.CurrencyResponse, tags=["Currencies"])
def read_currency(code: str, db: Session = Depends(get_db)):
    """Получить информацию о конкретной валюте по её коду (например, USD)."""
    db_currency = crud.get_currency_by_code(db, code)
    if db_currency is None:
        raise HTTPException(status_code=404, detail="Валюта не найдена")
    return db_currency

@app.post("/currencies", response_model=schemas.CurrencyResponse, status_code=status.HTTP_201_CREATED, tags=["Currencies"])
def create_currency(currency: schemas.CurrencyCreate, db: Session = Depends(get_db)):
    """Добавить новую валюту в систему."""
    # Проверяем, не существует ли уже такая валюта
    if crud.get_currency_by_code(db, currency.code):
        raise HTTPException(status_code=409, detail=f"Валюта с кодом {currency.code} уже существует")
    return crud.create_currency(db, currency)

# ========== МАРШРУТЫ: КУРСЫ ОБМЕНА ==========

@app.get("/exchangeRates", response_model=List[schemas.ExchangeRateResponse], tags=["Exchange Rates"])
def read_exchange_rates(db: Session = Depends(get_db)):
    """Получить список всех установленных курсов обмена."""
    return crud.get_all_exchange_rates(db)

@app.get("/exchangeRate/{pair}", response_model=schemas.ExchangeRateResponse, tags=["Exchange Rates"])
def read_exchange_rate(pair: str, db: Session = Depends(get_db)):
    """Получить курс для конкретной пары (например, USDEUR)."""
    if len(pair) != 6:
        raise HTTPException(status_code=400, detail="Код пары должен быть из 6 символов")
    
    base = pair[:3]
    target = pair[3:]
    db_rate = crud.get_exchange_rate_by_pair(db, base, target)
    if db_rate is None:
        raise HTTPException(status_code=404, detail="Курс для данной пары не найден")
    return db_rate

@app.post("/exchangeRates", response_model=schemas.ExchangeRateResponse, status_code=status.HTTP_201_CREATED, tags=["Exchange Rates"])
def create_exchange_rate(rate: schemas.ExchangeRateCreate, db: Session = Depends(get_db)):
    """Создать новый курс обмена для пары валют."""
    try:
        return crud.create_exchange_rate(db, rate)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        raise HTTPException(status_code=409, detail="Курс для этой пары уже существует")

@app.patch("/exchangeRate/{pair}", response_model=schemas.ExchangeRateResponse, tags=["Exchange Rates"])
def update_exchange_rate(pair: str, rate_data: schemas.ExchangeRateUpdate, db: Session = Depends(get_db)):
    """Обновить существующий курс обмена."""
    db_rate = crud.update_exchange_rate(db, pair, rate_data.rate)
    if db_rate is None:
        raise HTTPException(status_code=404, detail="Курс не найден в базе данных")
    return db_rate

# ========== МАРШРУТ: КОНВЕРТАЦИЯ (КАЛЬКУЛЯТОР) ==========

@app.get("/exchange", response_model=schemas.ExchangeResponse, tags=["Calculations"])
def exchange_currency(
    from_code: str = Query(..., alias="from"), # ищет "from"
    to_code: str = Query(..., alias="to"),     # ТЕПЕРЬ ищет "to"
    amount: Decimal = Query(...),              # ищет "amount"
    db: Session = Depends(get_db)
):

    """
    Конвертировать сумму из одной валюты в другую.
    Запрос: ?from=USD&to=EUR&amount=100
    """
    # 1. Ищем валюты в базе
    base_currency = crud.get_currency_by_code(db, from_code)
    target_currency = crud.get_currency_by_code(db, to_code)
    
    if not base_currency or not target_currency:
        raise HTTPException(status_code=404, detail="Одна или обе валюты не найдены")

    # 2. Вызываем расчет (убедитесь, что эта функция в calculator.py принимает эти аргументы)
    result = calculator.get_rate_and_convert(db, from_code, to_code, amount)
    
    if result is None:
        raise HTTPException(status_code=404, detail="Курс для обмена не найден")
    
    rate, converted_amount = result
    
    # 3. Возвращаем ответ по схеме ExchangeResponse
    return {
        "base_currency": base_currency,
        "target_currency": target_currency,
        "rate": rate,
        "amount": amount,
        "converted_amount": converted_amount
    }

@app.get("/", include_in_schema=False)
def root():
    """Информационное сообщение в корне API."""
    return {
        "message": "Currency Exchange API is running",
        "docs": "/docs",
        "version": "1.0.0"
    }
