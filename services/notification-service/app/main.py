from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, EmailStr
from datetime import datetime
import os
import logging
import smtplib
import httpx
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List, Dict, Any
from enum import Enum
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres123@localhost:5432/payment_gateway")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Email Configuration
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

# SMS Configuration (Twilio)
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

# Push Notification Configuration (Removed Firebase)

# Models
class NotificationChannel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"

class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    READ = "read"

class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = {'schema': 'notifications'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    channel = Column(String(20), nullable=False)
    status = Column(String(20), default=NotificationStatus.PENDING)
    
    # Channel-specific data
    email_address = Column(String(255))
    phone_number = Column(String(20))
    device_token = Column(String(500))
    
    # Template and data
    template_name = Column(String(100))
    template_data = Column(JSON)
    
    # Delivery tracking
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    read_at = Column(DateTime)
    failed_reason = Column(Text)
    
    # Metadata
    priority = Column(Integer, default=5)  # 1-10, 10 being highest
    expires_at = Column(DateTime)
    external_id = Column(String(100))  # ID from external service
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class NotificationTemplate(Base):
    __tablename__ = "notification_templates"
    __table_args__ = {'schema': 'notifications'}
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    title_template = Column(String(255), nullable=False)
    message_template = Column(Text, nullable=False)
    channel = Column(String(20), nullable=False)
    
    # Template variables (JSON array of variable names)
    variables = Column(JSON)
    
    # Channel-specific templates
    email_html_template = Column(Text)
    sms_template = Column(Text)
    push_template = Column(Text)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class UserNotificationPreference(Base):
    __tablename__ = "user_notification_preferences"
    __table_args__ = {'schema': 'notifications'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    category = Column(String(50), nullable=False)  # payment, transaction, security, marketing
    
    # Channel preferences
    email_enabled = Column(Boolean, default=True)
    sms_enabled = Column(Boolean, default=False)
    push_enabled = Column(Boolean, default=True)
    in_app_enabled = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class NotificationSend(BaseModel):
    user_id: int
    title: Optional[str] = None
    message: Optional[str] = None
    channels: List[NotificationChannel]
    template: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    priority: Optional[int] = 5

class NotificationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    channel: str
    status: str
    sent_at: Optional[datetime]
    delivered_at: Optional[datetime]
    read_at: Optional[datetime]
    created_at: datetime

class TemplateCreate(BaseModel):
    name: str
    title_template: str
    message_template: str
    channel: NotificationChannel
    variables: Optional[List[str]] = None
    email_html_template: Optional[str] = None
    sms_template: Optional[str] = None
    push_template: Optional[str] = None

class PreferenceUpdate(BaseModel):
    category: str
    email_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    push_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None

# FastAPI app
app = FastAPI(
    title="Notification Service",
    description="Multi-channel notification service",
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
def render_template(template: str, data: Dict[str, Any]) -> str:
    """Simple template rendering with variable substitution"""
    if not data:
        return template
    
    for key, value in data.items():
        template = template.replace(f"{{{key}}}", str(value))
    
    return template

async def get_user_preferences(user_id: int, category: str, db: Session) -> Dict[str, bool]:
    """Get user notification preferences"""
    prefs = db.query(UserNotificationPreference).filter(
        UserNotificationPreference.user_id == user_id,
        UserNotificationPreference.category == category
    ).first()
    
    if not prefs:
        # Create default preferences
        prefs = UserNotificationPreference(
            user_id=user_id,
            category=category
        )
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    
    return {
        "email": prefs.email_enabled,
        "sms": prefs.sms_enabled,
        "push": prefs.push_enabled,
        "in_app": prefs.in_app_enabled
    }

async def send_email(notification: Notification, db: Session):
    """Send email notification"""
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        logger.error("SMTP credentials not configured")
        notification.status = NotificationStatus.FAILED
        notification.failed_reason = "SMTP not configured"
        db.commit()
        return
    
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USERNAME
        msg['To'] = notification.email_address
        msg['Subject'] = notification.title
        
        msg.attach(MIMEText(notification.message, 'plain'))
        
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        notification.status = NotificationStatus.SENT
        notification.sent_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"Email sent to {notification.email_address}")
        
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        notification.status = NotificationStatus.FAILED
        notification.failed_reason = str(e)
        db.commit()

async def send_sms(notification: Notification, db: Session):
    """Send SMS notification via Twilio"""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.error("Twilio credentials not configured")
        notification.status = NotificationStatus.FAILED
        notification.failed_reason = "Twilio not configured"
        db.commit()
        return
    
    try:
        # Twilio API call would go here
        # For now, we'll simulate success
        notification.status = NotificationStatus.SENT
        notification.sent_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"SMS sent to {notification.phone_number}")
        
    except Exception as e:
        logger.error(f"Failed to send SMS: {e}")
        notification.status = NotificationStatus.FAILED
        notification.failed_reason = str(e)
        db.commit()

async def send_push_notification(notification: Notification, db: Session):
    """Send push notification (Firebase functionality removed)"""
    logger.info("Push notifications are no longer supported - Firebase functionality removed")
    notification.status = NotificationStatus.FAILED
    notification.failed_reason = "Push notifications not supported - Firebase removed"
    db.commit()

async def process_notification(notification: Notification, db: Session):
    """Process notification based on channel"""
    if notification.channel == NotificationChannel.EMAIL:
        await send_email(notification, db)
    elif notification.channel == NotificationChannel.SMS:
        await send_sms(notification, db)
    elif notification.channel == NotificationChannel.PUSH:
        await send_push_notification(notification, db)
    elif notification.channel == NotificationChannel.IN_APP:
        # In-app notifications are just stored in database
        notification.status = NotificationStatus.SENT
        notification.sent_at = datetime.utcnow()
        db.commit()

async def audit_log(action: str, user_id: Optional[int] = None, details: dict = None):
    """Send audit log to audit service"""
    try:
        audit_service_url = os.getenv("AUDIT_SERVICE_URL", "http://audit-service:8005")
        async with httpx.AsyncClient() as client:
            await client.post(f"{audit_service_url}/api/v1/audit/log", json={
                "user_id": user_id,
                "action": action,
                "service_name": "notification-service",
                "details": details or {}
            })
    except Exception as e:
        logger.error(f"Failed to send audit log: {e}")

# Routes
@app.get("/")
async def root():
    return {"message": "Notification Service", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "notification-service"}

@app.post("/send")
async def send_notification(
    notification_data: NotificationSend,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    notifications_created = []
    
    # Get user preferences
    category = "general"  # You might want to infer this from template or pass it
    preferences = await get_user_preferences(notification_data.user_id, category, db)
    
    # Get template if specified
    template = None
    if notification_data.template:
        template = db.query(NotificationTemplate).filter(
            NotificationTemplate.name == notification_data.template,
            NotificationTemplate.is_active == True
        ).first()
    
    for channel in notification_data.channels:
        # Check user preferences
        if not preferences.get(channel.value, True):
            continue
        
        # Prepare notification content
        title = notification_data.title
        message = notification_data.message
        
        if template:
            title = render_template(template.title_template, notification_data.data or {})
            message = render_template(template.message_template, notification_data.data or {})
        
        # Create notification record
        notification = Notification(
            user_id=notification_data.user_id,
            title=title,
            message=message,
            channel=channel.value,
            template_name=notification_data.template,
            template_data=notification_data.data,
            priority=notification_data.priority
        )
        
        # Set channel-specific data (you'd get this from user service)
        if channel == NotificationChannel.EMAIL:
            notification.email_address = f"user{notification_data.user_id}@example.com"  # Get from user service
        elif channel == NotificationChannel.SMS:
            notification.phone_number = "+1234567890"  # Get from user service
        elif channel == NotificationChannel.PUSH:
            notification.device_token = "device_token_here"  # Get from user service
        
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        notifications_created.append(notification.id)
        
        # Process notification in background
        background_tasks.add_task(process_notification, notification, db)
    
    # Audit log
    background_tasks.add_task(
        audit_log,
        "NOTIFICATION_SENT",
        notification_data.user_id,
        {"channels": [c.value for c in notification_data.channels], "template": notification_data.template}
    )
    
    return {
        "message": "Notifications queued successfully",
        "notification_ids": notifications_created
    }

@app.get("/list/{user_id}", response_model=List[NotificationResponse])
async def list_user_notifications(
    user_id: int,
    channel: Optional[NotificationChannel] = None,
    status: Optional[NotificationStatus] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    query = db.query(Notification).filter(Notification.user_id == user_id)
    
    if channel:
        query = query.filter(Notification.channel == channel)
    if status:
        query = query.filter(Notification.status == status)
    
    notifications = query.order_by(Notification.created_at.desc()).offset(offset).limit(limit).all()
    
    return [
        NotificationResponse(
            id=n.id,
            user_id=n.user_id,
            title=n.title,
            message=n.message,
            channel=n.channel,
            status=n.status,
            sent_at=n.sent_at,
            delivered_at=n.delivered_at,
            read_at=n.read_at,
            created_at=n.created_at
        ) for n in notifications
    ]

@app.put("/{notification_id}/read")
async def mark_as_read(notification_id: int, db: Session = Depends(get_db)):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification.status = NotificationStatus.READ
    notification.read_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Notification marked as read"}

@app.post("/templates", response_model=dict)
async def create_template(template_data: TemplateCreate, db: Session = Depends(get_db)):
    # Check if template already exists
    existing = db.query(NotificationTemplate).filter(NotificationTemplate.name == template_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Template already exists")
    
    template = NotificationTemplate(
        name=template_data.name,
        title_template=template_data.title_template,
        message_template=template_data.message_template,
        channel=template_data.channel.value,
        variables=template_data.variables,
        email_html_template=template_data.email_html_template,
        sms_template=template_data.sms_template,
        push_template=template_data.push_template
    )
    
    db.add(template)
    db.commit()
    db.refresh(template)
    
    return {"message": "Template created successfully", "template_id": template.id}

@app.get("/templates")
async def list_templates(db: Session = Depends(get_db)):
    templates = db.query(NotificationTemplate).filter(NotificationTemplate.is_active == True).all()
    
    return [
        {
            "id": t.id,
            "name": t.name,
            "title_template": t.title_template,
            "message_template": t.message_template,
            "channel": t.channel,
            "variables": t.variables,
            "created_at": t.created_at
        } for t in templates
    ]

@app.put("/preferences/{user_id}")
async def update_preferences(
    user_id: int,
    preference_data: PreferenceUpdate,
    db: Session = Depends(get_db)
):
    prefs = db.query(UserNotificationPreference).filter(
        UserNotificationPreference.user_id == user_id,
        UserNotificationPreference.category == preference_data.category
    ).first()
    
    if not prefs:
        prefs = UserNotificationPreference(
            user_id=user_id,
            category=preference_data.category
        )
        db.add(prefs)
    
    if preference_data.email_enabled is not None:
        prefs.email_enabled = preference_data.email_enabled
    if preference_data.sms_enabled is not None:
        prefs.sms_enabled = preference_data.sms_enabled
    if preference_data.push_enabled is not None:
        prefs.push_enabled = preference_data.push_enabled
    if preference_data.in_app_enabled is not None:
        prefs.in_app_enabled = preference_data.in_app_enabled
    
    prefs.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Preferences updated successfully"}

@app.get("/preferences/{user_id}")
async def get_preferences(user_id: int, db: Session = Depends(get_db)):
    prefs = db.query(UserNotificationPreference).filter(
        UserNotificationPreference.user_id == user_id
    ).all()
    
    return [
        {
            "category": p.category,
            "email_enabled": p.email_enabled,
            "sms_enabled": p.sms_enabled,
            "push_enabled": p.push_enabled,
            "in_app_enabled": p.in_app_enabled,
            "updated_at": p.updated_at
        } for p in prefs
    ]

@app.get("/stats")
async def get_notification_stats(db: Session = Depends(get_db)):
    from sqlalchemy import func
    
    # Get stats for the last 30 days
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    total_notifications = db.query(func.count(Notification.id)).filter(
        Notification.created_at >= thirty_days_ago
    ).scalar()
    
    status_stats = db.query(
        Notification.status,
        func.count(Notification.id)
    ).filter(
        Notification.created_at >= thirty_days_ago
    ).group_by(Notification.status).all()
    
    channel_stats = db.query(
        Notification.channel,
        func.count(Notification.id)
    ).filter(
        Notification.created_at >= thirty_days_ago
    ).group_by(Notification.channel).all()
    
    return {
        "total_notifications": total_notifications,
        "status_breakdown": {status: count for status, count in status_stats},
        "channel_breakdown": {channel: count for channel, count in channel_stats},
        "period": "30 days"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)