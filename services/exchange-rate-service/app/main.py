from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Numeric, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from datetime import datetime, timedelta
import os
import logging
import httpx
from typing import Optional, List, Dict
from decimal import Decimal

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres123@localhost:5432/payment_gateway")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    __table_args__ = {'schema': 'exchange_rates'}
    
    id = Column(Integer, primary_key=True, index=True)
    currency_code = Column(String(3), nullable=False)
    rate_to_bdt = Column(Numeric(10, 6), nullable=False)
    source = Column(String(50), default="manual")
    last_updated = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    is_active = Column(Boolean, default=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class RateResponse(BaseModel):
    currency_code: str
    rate_to_bdt: Decimal
    source: str
    last_updated: datetime
    expires_at: Optional[datetime]
    is_active: bool

class RateCalculationRequest(BaseModel):
    from_currency: str
    to_currency: str = "BDT"
    amount: Decimal
    service_fee_percentage: Optional[Decimal] = Decimal("2.0")

# FastAPI app
app = FastAPI(
    title="Exchange Rate Service",
    description="Currency exchange rate service",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Default exchange rates
DEFAULT_RATES = {
    "USD": Decimal("110.50"),
    "EUR": Decimal("120.75"),
    "GBP": Decimal("140.25"),
    "CAD": Decimal("82.30"),
    "AUD": Decimal("75.60"),
    "JPY": Decimal("0.78"),
    "CHF": Decimal("125.40"),
    "SGD": Decimal("82.15")
}

async def ensure_default_rates(db: Session):
    """Ensure default rates exist in database"""
    for currency, rate in DEFAULT_RATES.items():
        existing_rate = db.query(ExchangeRate).filter(
            ExchangeRate.currency_code == currency,
            ExchangeRate.is_active == True
        ).first()
        
        if not existing_rate:
            new_rate = ExchangeRate(
                currency_code=currency,
                rate_to_bdt=rate,
                source="default",
                expires_at=datetime.utcnow() + timedelta(hours=24)
            )
            db.add(new_rate)
    
    db.commit()

# Routes
@app.get("/")
async def root():
    return {"message": "Exchange Rate Service", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "exchange-rate-service"}

@app.get("/api/v1/rates/current")
async def get_current_rate(currency: str, db: Session = Depends(get_db)):
    """Get current exchange rate for a currency"""
    await ensure_default_rates(db)
    
    rate = db.query(ExchangeRate).filter(
        ExchangeRate.currency_code == currency.upper(),
        ExchangeRate.is_active == True
    ).first()
    
    if not rate:
        raise HTTPException(status_code=404, detail="Currency rate not found")
    
    return {
        "message": "Exchange rate retrieved successfully",
        "data": {
            "currency_code": rate.currency_code,
            "rate_to_bdt": float(rate.rate_to_bdt),
            "source": rate.source,
            "last_updated": rate.last_updated.isoformat(),
            "expires_at": rate.expires_at.isoformat() if rate.expires_at else None,
            "is_active": rate.is_active
        }
    }

@app.post("/api/v1/rates/calculate")
async def calculate_amount(
    calculation: RateCalculationRequest,
    db: Session = Depends(get_db)
):
    """Calculate BDT amount with service fees"""
    await ensure_default_rates(db)
    
    # Get exchange rate
    rate = db.query(ExchangeRate).filter(
        ExchangeRate.currency_code == calculation.from_currency.upper(),
        ExchangeRate.is_active == True
    ).first()
    
    if not rate:
        raise HTTPException(status_code=404, detail="Currency rate not found")
    
    # Calculate conversion
    exchange_rate = rate.rate_to_bdt
    converted_amount = calculation.amount * exchange_rate
    service_fee_amount = converted_amount * (calculation.service_fee_percentage / 100)
    total_amount = converted_amount + service_fee_amount
    
    return {
        "message": "Amount calculated successfully",
        "data": {
            "original_amount": float(calculation.amount),
            "from_currency": calculation.from_currency.upper(),
            "to_currency": calculation.to_currency,
            "exchange_rate": float(exchange_rate),
            "converted_amount": float(converted_amount),
            "service_fee_percentage": float(calculation.service_fee_percentage),
            "service_fee_amount": float(service_fee_amount),
            "total_amount": float(total_amount),
            "calculation_time": datetime.utcnow().isoformat()
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)