from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Numeric, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, EmailStr
from datetime import datetime
import os
import logging
import httpx
import json
import hashlib
import hmac
from typing import Optional, Dict, Any
from decimal import Decimal

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres123@localhost:5432/payment_gateway")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# PayPal Configuration
PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID")
PAYPAL_CLIENT_SECRET = os.getenv("PAYPAL_CLIENT_SECRET")
PAYPAL_MODE = os.getenv("PAYPAL_MODE", "sandbox")
PAYPAL_BASE_URL = "https://api.sandbox.paypal.com" if PAYPAL_MODE == "sandbox" else "https://api.paypal.com"

# SSLCommerz Configuration
SSLCOMMERZ_STORE_ID = os.getenv("SSLCOMMERZ_STORE_ID")
SSLCOMMERZ_STORE_PASSWORD = os.getenv("SSLCOMMERZ_STORE_PASSWORD")
SSLCOMMERZ_MODE = os.getenv("SSLCOMMERZ_MODE", "sandbox")
SSLCOMMERZ_BASE_URL = "https://sandbox.sslcommerz.com" if SSLCOMMERZ_MODE == "sandbox" else "https://securepay.sslcommerz.com"

# Models
class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = {'schema': 'payments'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    transaction_id = Column(String(100), unique=True, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), nullable=False)
    payment_method = Column(String(50), nullable=False)  # paypal, sslcommerz
    status = Column(String(20), default="pending")  # pending, completed, failed, refunded
    
    # PayPal fields
    paypal_payment_id = Column(String(100))
    paypal_payer_id = Column(String(100))
    paypal_order_id = Column(String(100))
    
    # SSLCommerz fields
    sslcz_tran_id = Column(String(100))
    sslcz_val_id = Column(String(100))
    sslcz_session_key = Column(String(255))
    
    # Gateway responses
    gateway_response = Column(Text)
    webhook_data = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class PaymentMethod(Base):
    __tablename__ = "payment_methods"
    __table_args__ = {'schema': 'payments'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    method_type = Column(String(50), nullable=False)  # paypal, bank_card
    provider = Column(String(50), nullable=False)
    account_identifier = Column(String(255))  # email for PayPal, masked card for cards
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Refund(Base):
    __tablename__ = "refunds"
    __table_args__ = {'schema': 'payments'}
    
    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, nullable=False)
    refund_amount = Column(Numeric(10, 2), nullable=False)
    reason = Column(String(255))
    status = Column(String(20), default="pending")
    gateway_refund_id = Column(String(100))
    gateway_response = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class PaymentInitiate(BaseModel):
    user_id: int
    amount: Decimal
    currency: str = "USD"
    payment_method: str  # paypal, sslcommerz
    return_url: Optional[str] = None
    cancel_url: Optional[str] = None

class PaymentConfirm(BaseModel):
    transaction_id: str
    payment_id: Optional[str] = None
    payer_id: Optional[str] = None

class PaymentResponse(BaseModel):
    id: int
    transaction_id: str
    amount: Decimal
    currency: str
    payment_method: str
    status: str
    payment_url: Optional[str] = None
    created_at: datetime

class RefundRequest(BaseModel):
    payment_id: int
    amount: Optional[Decimal] = None
    reason: Optional[str] = None

# FastAPI app
app = FastAPI(
    title="Payment Service",
    description="Payment processing service with PayPal and SSLCommerz integration",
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

async def get_paypal_access_token() -> str:
    """Get PayPal access token"""
    if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="PayPal credentials not configured")
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{PAYPAL_BASE_URL}/v1/oauth2/token",
            headers={"Accept": "application/json", "Accept-Language": "en_US"},
            auth=(PAYPAL_CLIENT_ID, PAYPAL_CLIENT_SECRET),
            data={"grant_type": "client_credentials"}
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to get PayPal access token")
        
        return response.json()["access_token"]

async def audit_log(action: str, user_id: Optional[int] = None, details: dict = None):
    """Send audit log to audit service"""
    try:
        audit_service_url = os.getenv("AUDIT_SERVICE_URL", "http://audit-service:8005")
        async with httpx.AsyncClient() as client:
            await client.post(f"{audit_service_url}/api/v1/audit/log", json={
                "user_id": user_id,
                "action": action,
                "service_name": "payment-service",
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
    return {"message": "Payment Service", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "payment-service"}

@app.post("/initiate", response_model=PaymentResponse)
async def initiate_payment(
    payment_data: PaymentInitiate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    transaction_id = generate_transaction_id()
    
    # Create payment record
    payment = Payment(
        user_id=payment_data.user_id,
        transaction_id=transaction_id,
        amount=payment_data.amount,
        currency=payment_data.currency,
        payment_method=payment_data.payment_method
    )
    
    db.add(payment)
    db.commit()
    db.refresh(payment)
    
    payment_url = None
    
    try:
        if payment_data.payment_method == "paypal":
            payment_url = await create_paypal_payment(payment, payment_data, db)
        elif payment_data.payment_method == "sslcommerz":
            payment_url = await create_sslcommerz_payment(payment, payment_data, db)
        else:
            raise HTTPException(status_code=400, detail="Unsupported payment method")
        
        # Audit log
        background_tasks.add_task(
            audit_log, 
            "PAYMENT_INITIATED", 
            payment_data.user_id, 
            {"transaction_id": transaction_id, "amount": str(payment_data.amount), "method": payment_data.payment_method}
        )
        
        return PaymentResponse(
            id=payment.id,
            transaction_id=transaction_id,
            amount=payment_data.amount,
            currency=payment_data.currency,
            payment_method=payment_data.payment_method,
            status=payment.status,
            payment_url=payment_url,
            created_at=payment.created_at
        )
        
    except Exception as e:
        payment.status = "failed"
        db.commit()
        logger.error(f"Payment initiation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def create_paypal_payment(payment: Payment, payment_data: PaymentInitiate, db: Session) -> str:
    """Create PayPal payment"""
    access_token = await get_paypal_access_token()
    
    payment_request = {
        "intent": "CAPTURE",
        "purchase_units": [{
            "amount": {
                "currency_code": payment_data.currency,
                "value": str(payment_data.amount)
            },
            "reference_id": payment.transaction_id
        }],
        "application_context": {
            "return_url": payment_data.return_url or "http://localhost/payment/success",
            "cancel_url": payment_data.cancel_url or "http://localhost/payment/cancel"
        }
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{PAYPAL_BASE_URL}/v2/checkout/orders",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}"
            },
            json=payment_request
        )
        
        if response.status_code != 201:
            raise HTTPException(status_code=500, detail="Failed to create PayPal payment")
        
        paypal_response = response.json()
        payment.paypal_order_id = paypal_response["id"]
        payment.gateway_response = json.dumps(paypal_response)
        db.commit()
        
        # Find approval URL
        for link in paypal_response.get("links", []):
            if link["rel"] == "approve":
                return link["href"]
        
        raise HTTPException(status_code=500, detail="PayPal approval URL not found")

async def create_sslcommerz_payment(payment: Payment, payment_data: PaymentInitiate, db: Session) -> str:
    """Create SSLCommerz payment"""
    if not SSLCOMMERZ_STORE_ID or not SSLCOMMERZ_STORE_PASSWORD:
        raise HTTPException(status_code=500, detail="SSLCommerz credentials not configured")
    
    # Convert to BDT if needed (assuming exchange rate service integration)
    bdt_amount = payment_data.amount
    if payment_data.currency != "BDT":
        # Get exchange rate from exchange rate service
        try:
            exchange_service_url = os.getenv("EXCHANGE_RATE_SERVICE_URL", "http://exchange-rate-service:8006")
            async with httpx.AsyncClient() as client:
                response = await client.post(f"{exchange_service_url}/api/v1/rates/calculate", json={
                    "from_currency": payment_data.currency,
                    "to_currency": "BDT",
                    "amount": float(payment_data.amount)
                })
                if response.status_code == 200:
                    bdt_amount = Decimal(str(response.json()["data"]["converted_amount"]))
        except Exception as e:
            logger.error(f"Failed to get exchange rate: {e}")
    
    sslcz_data = {
        "store_id": SSLCOMMERZ_STORE_ID,
        "store_passwd": SSLCOMMERZ_STORE_PASSWORD,
        "total_amount": str(bdt_amount),
        "currency": "BDT",
        "tran_id": payment.transaction_id,
        "success_url": payment_data.return_url or "http://localhost/payment/success",
        "fail_url": payment_data.cancel_url or "http://localhost/payment/cancel",
        "cancel_url": payment_data.cancel_url or "http://localhost/payment/cancel",
        "ipn_url": "http://localhost/api/payments/webhook/sslcommerz",
        "cus_name": "Customer",
        "cus_email": "customer@example.com",
        "cus_add1": "Dhaka",
        "cus_city": "Dhaka",
        "cus_country": "Bangladesh",
        "cus_phone": "01700000000",
        "shipping_method": "NO",
        "product_name": "Payment",
        "product_category": "Service",
        "product_profile": "general"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{SSLCOMMERZ_BASE_URL}/gwprocess/v4/api.php",
            data=sslcz_data
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to create SSLCommerz payment")
        
        sslcz_response = response.json()
        
        if sslcz_response.get("status") != "SUCCESS":
            raise HTTPException(status_code=500, detail="SSLCommerz payment creation failed")
        
        payment.sslcz_session_key = sslcz_response.get("sessionkey")
        payment.gateway_response = json.dumps(sslcz_response)
        db.commit()
        
        return sslcz_response.get("GatewayPageURL")

@app.post("/confirm")
async def confirm_payment(
    confirm_data: PaymentConfirm,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    payment = db.query(Payment).filter(Payment.transaction_id == confirm_data.transaction_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    try:
        if payment.payment_method == "paypal":
            await confirm_paypal_payment(payment, confirm_data, db)
        elif payment.payment_method == "sslcommerz":
            await confirm_sslcommerz_payment(payment, confirm_data, db)
        
        # Send notification
        background_tasks.add_task(
            send_notification,
            payment.user_id,
            "payment_confirmed",
            {"transaction_id": payment.transaction_id, "amount": str(payment.amount)}
        )
        
        # Audit log
        background_tasks.add_task(
            audit_log,
            "PAYMENT_CONFIRMED",
            payment.user_id,
            {"transaction_id": payment.transaction_id}
        )
        
        return {"message": "Payment confirmed successfully", "status": payment.status}
        
    except Exception as e:
        payment.status = "failed"
        db.commit()
        logger.error(f"Payment confirmation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def confirm_paypal_payment(payment: Payment, confirm_data: PaymentConfirm, db: Session):
    """Confirm PayPal payment"""
    access_token = await get_paypal_access_token()
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{PAYPAL_BASE_URL}/v2/checkout/orders/{payment.paypal_order_id}/capture",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}"
            }
        )
        
        if response.status_code != 201:
            raise HTTPException(status_code=500, detail="Failed to capture PayPal payment")
        
        capture_response = response.json()
        payment.status = "completed"
        payment.paypal_payment_id = capture_response["id"]
        payment.gateway_response = json.dumps(capture_response)
        db.commit()

async def confirm_sslcommerz_payment(payment: Payment, confirm_data: PaymentConfirm, db: Session):
    """Confirm SSLCommerz payment"""
    # In a real implementation, you would validate the payment with SSLCommerz
    # For now, we'll mark it as completed
    payment.status = "completed"
    payment.sslcz_val_id = confirm_data.payment_id
    db.commit()

@app.get("/status/{transaction_id}")
async def get_payment_status(transaction_id: str, db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.transaction_id == transaction_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    return {
        "transaction_id": payment.transaction_id,
        "status": payment.status,
        "amount": payment.amount,
        "currency": payment.currency,
        "payment_method": payment.payment_method,
        "created_at": payment.created_at,
        "updated_at": payment.updated_at
    }

@app.post("/refund")
async def create_refund(
    refund_data: RefundRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    payment = db.query(Payment).filter(Payment.id == refund_data.payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.status != "completed":
        raise HTTPException(status_code=400, detail="Payment is not completed")
    
    refund_amount = refund_data.amount or payment.amount
    
    refund = Refund(
        payment_id=payment.id,
        refund_amount=refund_amount,
        reason=refund_data.reason
    )
    
    db.add(refund)
    db.commit()
    db.refresh(refund)
    
    # Process refund based on payment method
    try:
        if payment.payment_method == "paypal":
            await process_paypal_refund(payment, refund, db)
        elif payment.payment_method == "sslcommerz":
            await process_sslcommerz_refund(payment, refund, db)
        
        # Audit log
        background_tasks.add_task(
            audit_log,
            "REFUND_PROCESSED",
            payment.user_id,
            {"transaction_id": payment.transaction_id, "refund_amount": str(refund_amount)}
        )
        
        return {"message": "Refund processed successfully", "refund_id": refund.id}
        
    except Exception as e:
        refund.status = "failed"
        db.commit()
        logger.error(f"Refund processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_paypal_refund(payment: Payment, refund: Refund, db: Session):
    """Process PayPal refund"""
    access_token = await get_paypal_access_token()
    
    refund_request = {
        "amount": {
            "value": str(refund.refund_amount),
            "currency_code": payment.currency
        }
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{PAYPAL_BASE_URL}/v2/payments/captures/{payment.paypal_payment_id}/refund",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}"
            },
            json=refund_request
        )
        
        if response.status_code != 201:
            raise HTTPException(status_code=500, detail="Failed to process PayPal refund")
        
        refund_response = response.json()
        refund.status = "completed"
        refund.gateway_refund_id = refund_response["id"]
        refund.gateway_response = json.dumps(refund_response)
        db.commit()

async def process_sslcommerz_refund(payment: Payment, refund: Refund, db: Session):
    """Process SSLCommerz refund"""
    # SSLCommerz refund implementation would go here
    # For now, we'll mark it as completed
    refund.status = "completed"
    db.commit()

@app.post("/webhook/paypal")
async def paypal_webhook(request_data: dict, db: Session = Depends(get_db)):
    """Handle PayPal webhooks"""
    # Implement PayPal webhook verification and processing
    logger.info(f"PayPal webhook received: {request_data}")
    return {"status": "received"}

@app.post("/webhook/sslcommerz")
async def sslcommerz_webhook(request_data: dict, db: Session = Depends(get_db)):
    """Handle SSLCommerz IPN"""
    # Implement SSLCommerz IPN verification and processing
    logger.info(f"SSLCommerz IPN received: {request_data}")
    return {"status": "received"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)