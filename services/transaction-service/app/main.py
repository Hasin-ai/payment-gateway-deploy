from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Numeric, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from datetime import datetime, timedelta
import os
import logging
import httpx
from typing import Optional, List
from decimal import Decimal
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres123@localhost:5432/payment_gateway")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class TransactionStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = {'schema': 'transactions'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    transaction_id = Column(String(100), unique=True, nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), nullable=False)
    converted_amount = Column(Numeric(15, 2))  # Amount in BDT
    exchange_rate = Column(Numeric(10, 6))
    fees = Column(Numeric(10, 2), default=0)
    net_amount = Column(Numeric(15, 2))
    
    transaction_type = Column(String(50), nullable=False)  # send, receive, exchange
    status = Column(String(20), default=TransactionStatus.PENDING)
    payment_method = Column(String(50))
    
    # Recipient information
    recipient_email = Column(String(255))
    recipient_name = Column(String(255))
    
    # Reference IDs
    payment_reference = Column(String(100))
    external_reference = Column(String(100))
    
    # Metadata
    description = Column(Text)
    meta_data = Column(Text)  # JSON string for additional data
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)

class TransactionLimit(Base):
    __tablename__ = "transaction_limits"
    __table_args__ = {'schema': 'transactions'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False)
    
    # Limits
    daily_limit = Column(Numeric(15, 2), default=1000)
    monthly_limit = Column(Numeric(15, 2), default=25000)
    yearly_limit = Column(Numeric(15, 2), default=100000)
    transaction_limit = Column(Numeric(15, 2), default=5000)
    
    # Current usage
    daily_used = Column(Numeric(15, 2), default=0)
    monthly_used = Column(Numeric(15, 2), default=0)
    yearly_used = Column(Numeric(15, 2), default=0)
    
    # Reset dates
    daily_reset = Column(DateTime, default=datetime.utcnow)
    monthly_reset = Column(DateTime, default=datetime.utcnow)
    yearly_reset = Column(DateTime, default=datetime.utcnow)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TransactionFee(Base):
    __tablename__ = "transaction_fees"
    __table_args__ = {'schema': 'transactions'}
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_type = Column(String(50), nullable=False)
    currency = Column(String(3), nullable=False)
    percentage = Column(Numeric(5, 4), default=0)  # 2.5% = 0.025
    fixed_amount = Column(Numeric(10, 2), default=0)
    minimum_fee = Column(Numeric(10, 2), default=0)
    maximum_fee = Column(Numeric(10, 2))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class TransactionCreate(BaseModel):
    user_id: int
    amount: Decimal
    currency: str
    transaction_type: str
    recipient_email: Optional[str] = None
    recipient_name: Optional[str] = None
    description: Optional[str] = None

class TransactionResponse(BaseModel):
    id: int
    transaction_id: str
    user_id: int
    amount: Decimal
    currency: str
    converted_amount: Optional[Decimal]
    exchange_rate: Optional[Decimal]
    fees: Decimal
    net_amount: Optional[Decimal]
    transaction_type: str
    status: str
    payment_method: Optional[str]
    recipient_email: Optional[str]
    recipient_name: Optional[str]
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

class TransactionUpdate(BaseModel):
    status: Optional[TransactionStatus] = None
    payment_method: Optional[str] = None
    payment_reference: Optional[str] = None
    external_reference: Optional[str] = None

class LimitResponse(BaseModel):
    currency: str
    daily_limit: Decimal
    monthly_limit: Decimal
    yearly_limit: Decimal
    transaction_limit: Decimal
    daily_used: Decimal
    monthly_used: Decimal
    yearly_used: Decimal
    daily_remaining: Decimal
    monthly_remaining: Decimal
    yearly_remaining: Decimal

# FastAPI app
app = FastAPI(
    title="Transaction Service",
    description="Transaction management and limits service",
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

# Utility functions
def generate_transaction_id() -> str:
    import uuid
    return f"TXN_{uuid.uuid4().hex[:12].upper()}"

async def get_exchange_rate(from_currency: str, to_currency: str = "BDT", amount: Decimal = None):
    """Get exchange rate from exchange rate service"""
    try:
        exchange_service_url = os.getenv("EXCHANGE_RATE_SERVICE_URL", "http://exchange-rate-service:8006")
        async with httpx.AsyncClient() as client:
            if amount:
                response = await client.post(f"{exchange_service_url}/api/v1/rates/calculate", json={
                    "from_currency": from_currency,
                    "to_currency": to_currency,
                    "amount": float(amount)
                })
                if response.status_code == 200:
                    data = response.json()["data"]
                    return {
                        "rate": Decimal(str(data["exchange_rate"])),
                        "converted_amount": Decimal(str(data["converted_amount"])),
                        "fees": Decimal(str(data.get("service_fee_amount", 0)))
                    }
            else:
                response = await client.get(f"{exchange_service_url}/api/v1/rates/current", params={"currency": from_currency})
                if response.status_code == 200:
                    data = response.json()["data"]
                    return {"rate": Decimal(str(data["rate_to_bdt"]))}
    except Exception as e:
        logger.error(f"Failed to get exchange rate: {e}")
    return None

def calculate_fees(transaction_type: str, currency: str, amount: Decimal, db: Session) -> Decimal:
    """Calculate transaction fees"""
    fee_config = db.query(TransactionFee).filter(
        TransactionFee.transaction_type == transaction_type,
        TransactionFee.currency == currency,
        TransactionFee.is_active == True
    ).first()
    
    if not fee_config:
        # Default fee: 2% with minimum 10 BDT
        percentage_fee = amount * Decimal("0.02")
        return max(percentage_fee, Decimal("10"))
    
    percentage_fee = amount * fee_config.percentage
    fixed_fee = fee_config.fixed_amount
    total_fee = percentage_fee + fixed_fee
    
    if fee_config.minimum_fee:
        total_fee = max(total_fee, fee_config.minimum_fee)
    if fee_config.maximum_fee:
        total_fee = min(total_fee, fee_config.maximum_fee)
    
    return total_fee

def check_transaction_limits(user_id: int, currency: str, amount: Decimal, db: Session) -> bool:
    """Check if transaction is within limits"""
    limits = db.query(TransactionLimit).filter(
        TransactionLimit.user_id == user_id,
        TransactionLimit.currency == currency
    ).first()
    
    if not limits:
        # Create default limits
        limits = TransactionLimit(user_id=user_id, currency=currency)
        db.add(limits)
        db.commit()
        db.refresh(limits)
    
    # Reset counters if needed
    now = datetime.utcnow()
    if now.date() > limits.daily_reset.date():
        limits.daily_used = 0
        limits.daily_reset = now
    
    if now.month != limits.monthly_reset.month or now.year != limits.monthly_reset.year:
        limits.monthly_used = 0
        limits.monthly_reset = now
    
    if now.year != limits.yearly_reset.year:
        limits.yearly_used = 0
        limits.yearly_reset = now
    
    db.commit()
    
    # Check limits
    if amount > limits.transaction_limit:
        return False
    if limits.daily_used + amount > limits.daily_limit:
        return False
    if limits.monthly_used + amount > limits.monthly_limit:
        return False
    if limits.yearly_used + amount > limits.yearly_limit:
        return False
    
    return True

def update_transaction_limits(user_id: int, currency: str, amount: Decimal, db: Session):
    """Update transaction limits usage"""
    limits = db.query(TransactionLimit).filter(
        TransactionLimit.user_id == user_id,
        TransactionLimit.currency == currency
    ).first()
    
    if limits:
        limits.daily_used += amount
        limits.monthly_used += amount
        limits.yearly_used += amount
        db.commit()

async def audit_log(action: str, user_id: Optional[int] = None, details: dict = None):
    """Send audit log to audit service"""
    try:
        audit_service_url = os.getenv("AUDIT_SERVICE_URL", "http://audit-service:8005")
        async with httpx.AsyncClient() as client:
            await client.post(f"{audit_service_url}/api/v1/audit/log", json={
                "user_id": user_id,
                "action": action,
                "service_name": "transaction-service",
                "details": details or {}
            })
    except Exception as e:
        logger.error(f"Failed to send audit log: {e}")

async def send_notification(user_id: int, template: str, data: dict):
    """Send notification via notification service"""
    try:
        notification_service_url = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8004")
        async with httpx.AsyncClient() as client:
            await client.post(f"{notification_service_url}/api/v1/notifications/send", json={
                "user_id": user_id,
                "template": template,
                "data": data,
                "channels": ["email"]
            })
    except Exception as e:
        logger.error(f"Failed to send notification: {e}")

# Routes
@app.get("/")
async def root():
    return {"message": "Transaction Service", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "transaction-service"}

@app.post("/create", response_model=TransactionResponse)
async def create_transaction(
    transaction_data: TransactionCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    # Check transaction limits
    if not check_transaction_limits(transaction_data.user_id, transaction_data.currency, transaction_data.amount, db):
        raise HTTPException(status_code=400, detail="Transaction exceeds limits")
    
    # Generate transaction ID
    transaction_id = generate_transaction_id()
    
    # Get exchange rate if needed
    exchange_data = None
    converted_amount = None
    if transaction_data.currency != "BDT":
        exchange_data = await get_exchange_rate(transaction_data.currency, "BDT", transaction_data.amount)
        if exchange_data:
            converted_amount = exchange_data["converted_amount"]
    
    # Calculate fees
    fees = calculate_fees(transaction_data.transaction_type, transaction_data.currency, transaction_data.amount, db)
    net_amount = transaction_data.amount - fees
    
    # Create transaction
    transaction = Transaction(
        user_id=transaction_data.user_id,
        transaction_id=transaction_id,
        amount=transaction_data.amount,
        currency=transaction_data.currency,
        converted_amount=converted_amount,
        exchange_rate=exchange_data["rate"] if exchange_data else None,
        fees=fees,
        net_amount=net_amount,
        transaction_type=transaction_data.transaction_type,
        recipient_email=transaction_data.recipient_email,
        recipient_name=transaction_data.recipient_name,
        description=transaction_data.description
    )
    
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    
    # Update limits
    update_transaction_limits(transaction_data.user_id, transaction_data.currency, transaction_data.amount, db)
    
    # Audit log
    background_tasks.add_task(
        audit_log,
        "TRANSACTION_CREATED",
        transaction_data.user_id,
        {"transaction_id": transaction_id, "amount": str(transaction_data.amount), "type": transaction_data.transaction_type}
    )
    
    return TransactionResponse(
        id=transaction.id,
        transaction_id=transaction.transaction_id,
        user_id=transaction.user_id,
        amount=transaction.amount,
        currency=transaction.currency,
        converted_amount=transaction.converted_amount,
        exchange_rate=transaction.exchange_rate,
        fees=transaction.fees,
        net_amount=transaction.net_amount,
        transaction_type=transaction.transaction_type,
        status=transaction.status,
        payment_method=transaction.payment_method,
        recipient_email=transaction.recipient_email,
        recipient_name=transaction.recipient_name,
        description=transaction.description,
        created_at=transaction.created_at,
        updated_at=transaction.updated_at
    )

@app.get("/list", response_model=List[TransactionResponse])
async def list_transactions(
    user_id: Optional[int] = Query(None),
    status: Optional[TransactionStatus] = Query(None),
    transaction_type: Optional[str] = Query(None),
    currency: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    db: Session = Depends(get_db)
):
    query = db.query(Transaction)
    
    if user_id:
        query = query.filter(Transaction.user_id == user_id)
    if status:
        query = query.filter(Transaction.status == status)
    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    if currency:
        query = query.filter(Transaction.currency == currency)
    
    transactions = query.order_by(Transaction.created_at.desc()).offset(offset).limit(limit).all()
    
    return [
        TransactionResponse(
            id=t.id,
            transaction_id=t.transaction_id,
            user_id=t.user_id,
            amount=t.amount,
            currency=t.currency,
            converted_amount=t.converted_amount,
            exchange_rate=t.exchange_rate,
            fees=t.fees,
            net_amount=t.net_amount,
            transaction_type=t.transaction_type,
            status=t.status,
            payment_method=t.payment_method,
            recipient_email=t.recipient_email,
            recipient_name=t.recipient_name,
            description=t.description,
            created_at=t.created_at,
            updated_at=t.updated_at
        ) for t in transactions
    ]

@app.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(transaction_id: str, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    return TransactionResponse(
        id=transaction.id,
        transaction_id=transaction.transaction_id,
        user_id=transaction.user_id,
        amount=transaction.amount,
        currency=transaction.currency,
        converted_amount=transaction.converted_amount,
        exchange_rate=transaction.exchange_rate,
        fees=transaction.fees,
        net_amount=transaction.net_amount,
        transaction_type=transaction.transaction_type,
        status=transaction.status,
        payment_method=transaction.payment_method,
        recipient_email=transaction.recipient_email,
        recipient_name=transaction.recipient_name,
        description=transaction.description,
        created_at=transaction.created_at,
        updated_at=transaction.updated_at
    )

@app.put("/{transaction_id}")
async def update_transaction(
    transaction_id: str,
    update_data: TransactionUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    transaction = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    if update_data.status:
        transaction.status = update_data.status
        if update_data.status == TransactionStatus.COMPLETED:
            transaction.completed_at = datetime.utcnow()
    
    if update_data.payment_method:
        transaction.payment_method = update_data.payment_method
    if update_data.payment_reference:
        transaction.payment_reference = update_data.payment_reference
    if update_data.external_reference:
        transaction.external_reference = update_data.external_reference
    
    transaction.updated_at = datetime.utcnow()
    db.commit()
    
    # Send notification for status changes
    if update_data.status:
        background_tasks.add_task(
            send_notification,
            transaction.user_id,
            "transaction_status_updated",
            {"transaction_id": transaction_id, "status": update_data.status}
        )
    
    # Audit log
    background_tasks.add_task(
        audit_log,
        "TRANSACTION_UPDATED",
        transaction.user_id,
        {"transaction_id": transaction_id, "changes": update_data.dict(exclude_unset=True)}
    )
    
    return {"message": "Transaction updated successfully"}

@app.get("/limits/{user_id}", response_model=List[LimitResponse])
async def get_user_limits(user_id: int, db: Session = Depends(get_db)):
    limits = db.query(TransactionLimit).filter(TransactionLimit.user_id == user_id).all()
    
    result = []
    for limit in limits:
        result.append(LimitResponse(
            currency=limit.currency,
            daily_limit=limit.daily_limit,
            monthly_limit=limit.monthly_limit,
            yearly_limit=limit.yearly_limit,
            transaction_limit=limit.transaction_limit,
            daily_used=limit.daily_used,
            monthly_used=limit.monthly_used,
            yearly_used=limit.yearly_used,
            daily_remaining=limit.daily_limit - limit.daily_used,
            monthly_remaining=limit.monthly_limit - limit.monthly_used,
            yearly_remaining=limit.yearly_limit - limit.yearly_used
        ))
    
    return result

@app.get("/analytics/summary")
async def get_transaction_analytics(
    user_id: Optional[int] = Query(None),
    days: int = Query(30, le=365),
    db: Session = Depends(get_db)
):
    from sqlalchemy import func
    
    start_date = datetime.utcnow() - timedelta(days=days)
    query = db.query(Transaction).filter(Transaction.created_at >= start_date)
    
    if user_id:
        query = query.filter(Transaction.user_id == user_id)
    
    transactions = query.all()
    
    # Calculate analytics
    total_transactions = len(transactions)
    total_amount = sum(t.amount for t in transactions)
    total_fees = sum(t.fees for t in transactions)
    
    status_breakdown = {}
    currency_breakdown = {}
    type_breakdown = {}
    
    for t in transactions:
        status_breakdown[t.status] = status_breakdown.get(t.status, 0) + 1
        currency_breakdown[t.currency] = currency_breakdown.get(t.currency, 0) + float(t.amount)
        type_breakdown[t.transaction_type] = type_breakdown.get(t.transaction_type, 0) + 1
    
    return {
        "period_days": days,
        "total_transactions": total_transactions,
        "total_amount": total_amount,
        "total_fees": total_fees,
        "status_breakdown": status_breakdown,
        "currency_breakdown": currency_breakdown,
        "type_breakdown": type_breakdown,
        "average_transaction_amount": total_amount / total_transactions if total_transactions > 0 else 0
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)