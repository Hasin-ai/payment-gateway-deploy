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
import asyncio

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

app = FastAPI(
    title="Exchange Rate Service",
    description="Currency exchange rate service",
    version="1.0.0"
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(AuthMiddleware)

# Include routers
app.include_router(rates.router, prefix="/api/v1/rates", tags=["Exchange Rates"])

@app.get("/health")
async def health_check():
    """Health check endpoint for service monitoring"""
    return {
        "status": "healthy", 
        "service": "exchange-rate-service",
        "version": "1.0.0"
    }

@app.get("/")
async def root():
    """Root endpoint with service information"""
    return {
        "message": "Payment Gateway Exchange Rate Service", 
        "version": "1.0.0",
        "description": "Real-time currency exchange rate service"
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.SERVICE_PORT,
        reload=settings.DEBUG
    )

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

class RateCalculationResponse(BaseModel):
    original_amount: Decimal
    from_currency: str
    to_currency: str
    exchange_rate: Decimal
    converted_amount: Decimal
    service_fee_percentage: Decimal
    service_fee_amount: Decimal
    total_amount: Decimal
    calculation_time: datetime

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

# Default exchange rates (for demo purposes)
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

async def audit_log(action: str, details: dict = None):
    """Send audit log to audit service"""
    try:
        audit_service_url = os.getenv("AUDIT_SERVICE_URL", "http://audit-service:8005")
        async with httpx.AsyncClient() as client:
            await client.post(f"{audit_service_url}/api/v1/audit/log", json={
                "user_id": None,
                "action": action,
                "service_name": "exchange-rate-service",
                "details": details or {}
            })
    except Exception as e:
        logger.error(f"Failed to send audit log: {e}")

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

@app.get("/api/v1/rates/all")
async def get_all_rates(db: Session = Depends(get_db)):
    """Get all current exchange rates"""
    await ensure_default_rates(db)
    
    rates = db.query(ExchangeRate).filter(ExchangeRate.is_active == True).all()
    
    return {
        "message": "All exchange rates retrieved successfully",
        "data": {
            "rates": [
                {
                    "currency_code": rate.currency_code,
                    "rate_to_bdt": float(rate.rate_to_bdt),
                    "source": rate.source,
                    "last_updated": rate.last_updated.isoformat(),
                    "expires_at": rate.expires_at.isoformat() if rate.expires_at else None,
                    "is_active": rate.is_active
                } for rate in rates
            ],
            "base_currency": "BDT",
            "last_updated": datetime.utcnow().isoformat()
        }
    }

@app.post("/api/v1/rates/calculate")
async def calculate_amount(
    calculation: RateCalculationRequest,
    background_tasks: BackgroundTasks,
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
    
    # Audit log
    background_tasks.add_task(
        audit_log,
        "RATE_CALCULATION",
        {
            "from_currency": calculation.from_currency,
            "amount": str(calculation.amount),
            "rate": str(exchange_rate),
            "total_bdt": str(total_amount)
        }
    )
    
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

@app.get("/api/v1/rates/history/{currency_code}")
async def get_rate_history(currency_code: str, days: int = 7, db: Session = Depends(get_db)):
    """Get historical exchange rates"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    rates = db.query(ExchangeRate).filter(
        ExchangeRate.currency_code == currency_code.upper(),
        ExchangeRate.last_updated >= start_date
    ).order_by(ExchangeRate.last_updated.desc()).all()
    
    return {
        "message": "Rate history retrieved successfully",
        "data": {
            "currency_code": currency_code.upper(),
            "rates": [
                {
                    "currency_code": rate.currency_code,
                    "rate_to_bdt": float(rate.rate_to_bdt),
                    "source": rate.source,
                    "last_updated": rate.last_updated.isoformat(),
                    "expires_at": rate.expires_at.isoformat() if rate.expires_at else None,
                    "is_active": rate.is_active
                } for rate in rates
            ],
            "period_start": start_date.isoformat(),
            "period_end": datetime.utcnow().isoformat()
        }
    }

@app.post("/api/v1/rates/update")
async def update_rates(
    currencies: Optional[List[str]] = None,
    force: bool = False,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db)
):
    """Manually trigger rate updates"""
    update_id = f"manual-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    # For demo purposes, just refresh the default rates
    await ensure_default_rates(db)
    
    # Audit log
    background_tasks.add_task(
        audit_log,
        "RATES_UPDATED",
        {"update_id": update_id, "currencies": currencies or "all", "force": force}
    )
    
    return {
        "message": "Rate update initiated successfully",
        "data": {
            "update_id": update_id,
            "status": "initiated",
            "currencies": currencies or list(DEFAULT_RATES.keys())
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)