"""
Главный файл приложения.
Здесь определены все маршруты API и логика запуска.
"""

import os
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import List

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app import calculator, crud, schemas
from app.auth import verify_admin, verify_api_key
from app.database import Base, engine, get_db
from app.models import Currency, ExchangeRate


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
    lifespan=lifespan,
)

# ========== 11.2. Настройка CORS ==========

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://yourdomain.com",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)

# ========== МАРШРУТЫ: ВАЛЮТЫ ==========


@app.get(
    "/currencies",
    response_model=List[schemas.CurrencyResponse],
    tags=["Currencies"]
)
def read_currencies(db: Session = Depends(get_db)):
    """Получить список всех доступных валют."""
    return crud.get_all_currencies(db)


@app.get(
    "/currency/{code}",
    response_model=schemas.CurrencyResponse,
    tags=["Currencies"]
)
def read_currency(code: str, db: Session = Depends(get_db)):
    """Получить информацию о конкретной валюте по её коду."""
    db_currency = crud.get_currency_by_code(db, code)
    if db_currency is None:
        raise HTTPException(status_code=404, detail="Валюта не найдена")
    return db_currency


@app.post(
    "/currencies",
    response_model=schemas.CurrencyResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Currencies"],
)
def create_currency(
    currency: schemas.CurrencyCreate,
    db: Session = Depends(get_db)
):
    """Добавить новую валюту в систему."""
    if crud.get_currency_by_code(db, currency.code):
        raise HTTPException(
            status_code=409,
            detail=f"Валюта с кодом {currency.code} уже существует"
        )
    return crud.create_currency(db, currency)


# ========== МАРШРУТЫ: КУРСЫ ОБМЕНА ==========


@app.get(
    "/exchangeRates",
    response_model=List[schemas.ExchangeRateResponse],
    tags=["Exchange Rates"],
)
def read_exchange_rates(db: Session = Depends(get_db)):
    """Получить список всех установленных курсов обмена."""
    return crud.get_all_exchange_rates(db)


@app.get(
    "/exchangeRate/{pair}",
    response_model=schemas.ExchangeRateResponse,
    tags=["Exchange Rates"],
)
def read_exchange_rate(pair: str, db: Session = Depends(get_db)):
    """Получить курс для конкретной пары (например, USDEUR)."""
    if len(pair) != 6:
        raise HTTPException(
            status_code=400,
            detail="Код пары должен быть из 6 символов"
        )

    base = pair[:3]
    target = pair[3:]
    db_rate = crud.get_exchange_rate_by_pair(db, base, target)
    if db_rate is None:
        raise HTTPException(
            status_code=404,
            detail="Курс для данной пары не найден"
        )
    return db_rate


@app.post(
    "/exchangeRates",
    response_model=schemas.ExchangeRateResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Exchange Rates"],
)
def create_exchange_rate(
    rate: schemas.ExchangeRateCreate,
    db: Session = Depends(get_db)
):
    """Создать новый курс обмена для пары валют."""
    try:
        return crud.create_exchange_rate(db, rate)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=409,
            detail="Курс для этой пары уже существует"
        )


@app.patch(
    "/exchangeRate/{pair}",
    response_model=schemas.ExchangeRateResponse,
    tags=["Exchange Rates"],
)
def update_exchange_rate(
    pair: str,
    rate_data: schemas.ExchangeRateUpdate,
    db: Session = Depends(get_db)
):
    """Обновить существующий курс обмена."""
    db_rate = crud.update_exchange_rate(db, pair, rate_data.rate)
    if db_rate is None:
        raise HTTPException(
            status_code=404,
            detail="Курс не найден в базе данных"
        )
    return db_rate


# ========== МАРШРУТ: КОНВЕРТАЦИЯ (КАЛЬКУЛЯТОР) ==========


@app.get(
    "/exchange",
    response_model=schemas.ExchangeResponse,
    tags=["Calculations"]
)
def exchange_currency(
    from_code: str = Query(..., alias="from"),
    to_code: str = Query(..., alias="to"),
    amount: Decimal = Query(...),
    db: Session = Depends(get_db),
):
    """Конвертировать сумму из одной валюты в другую."""
    base_currency = crud.get_currency_by_code(db, from_code)
    target_currency = crud.get_currency_by_code(db, to_code)

    if not base_currency or not target_currency:
        raise HTTPException(
            status_code=404, detail="Валюта не найдена"
        )

    result = calculator.get_rate_and_convert(db, from_code, to_code, amount)

    if result is None:
        raise HTTPException(status_code=404, detail="Курс для обмена не найден")

    rate, converted_amount = result

    return {
        "base_currency": base_currency,
        "target_currency": target_currency,
        "rate": rate,
        "amount": amount,
        "converted_amount": converted_amount,
    }


# ========== ЗАЩИЩЕННЫЕ ЭНДПОИНТЫ (ADMIN) ==========


@app.post(
    "/admin/reset-rates",
    tags=["Admin"],
    summary="Сбросить все курсы (только администратор)"
)
def reset_all_rates(
    admin: str = Depends(verify_admin),
    db: Session = Depends(get_db)
):
    """Сброс всех курсов обмена."""
    count = db.query(ExchangeRate).delete()
    db.commit()
    return {
        "status": "success",
        "message": f"Удалено курсов: {count}",
        "admin": admin
    }


@app.get(
    "/admin/stats",
    tags=["Admin"],
    summary="Статистика системы (только администратор)"
)
def get_system_stats(
    admin: str = Depends(verify_admin),
    db: Session = Depends(get_db)
):
    """Сбор статистики для мониторинга."""
    currencies_count = db.query(Currency).count()
    rates_count = db.query(ExchangeRate).count()

    db_size = 0.0
    if os.path.exists("currencies.db"):
        db_size = os.path.getsize("currencies.db") / 1024  # KB

    return {
        "currencies_count": currencies_count,
        "exchange_rates_count": rates_count,
        "database_size_kb": round(db_size, 2),
        "timestamp": __import__('datetime').datetime.now().isoformat(),
        "admin": admin
    }


@app.get(
    "/mobile/rates",
    tags=["Mobile"],
    summary="Список курсов для мобильного приложения"
)
def get_mobile_rates(
    api_key: str = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Эндпоинт для мобильных приложений с API-ключом."""
    rates = crud.get_all_exchange_rates(db)
    return [
        {
            "from": rate.base_currency.code,
            "to": rate.target_currency.code,
            "rate": float(rate.rate),
            "updated": rate.id
        }
        for rate in rates
    ]


@app.get("/", include_in_schema=False)
def root():
    """Информационное сообщение в корне API."""
    return {
        "message": "Currency Exchange API is running",
        "docs": "/docs",
        "version": "1.0.0",
    }

# ========== Новые эндпоинты для управления активностью валют ==========
@app.patch(
    "/currency/{code}/deactivate",
    tags=["Admin"],
    summary="Деактивировать валюту (только администратор)",
    description="Скрывает валюту из списка, но не удаляет её",
)
def deactivate_currency_endpoint(
    # 12.6. Шаг 5: Обновление тестов
    # Добавляем тесты в tests/test_crud.py :
    code: str,
    admin: str = Depends(verify_admin),
    db: Session = Depends(get_db),
):
    """PATCH /currency/USD/deactivate"""
    if crud.deactivate_currency(db, code):
        return {
            "status": "success",
            "message": f"Валюта {code} деактивирована",
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Валюта {code} не найдена",
        )


@app.patch(
    "/currency/{code}/activate",
    tags=["Admin"],
    summary="Активировать валюту (только администратор)",
)
def activate_currency_endpoint(
    code: str,
    admin: str = Depends(verify_admin),
    db: Session = Depends(get_db),
):
    """PATCH /currency/USD/activate"""
    if crud.activate_currency(db, code):
        return {
            "status": "success",
            "message": f"Валюта {code} активирована",
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Валюта {code} не найдена",
        )
