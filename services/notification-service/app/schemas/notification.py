from pydantic import BaseModel, EmailStr, validator
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

class NotificationChannel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"

class NotificationType(str, Enum):
    TRANSACTION_CREATED = "transaction_created"
    TRANSACTION_COMPLETED = "transaction_completed"
    PAYMENT_COMPLETED = "payment_completed"
    PAYMENT_FAILED = "payment_failed"
    SECURITY_ALERT = "security_alert"
    RATE_CHANGE = "rate_change"
    LIMIT_EXCEEDED = "limit_exceeded"
    MARKETING = "marketing"
    WELCOME = "welcome"

class Priority(str, Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"

class NotificationSend(BaseModel):
    user_id: int
    notification_type: NotificationType
    channels: List[NotificationChannel]
    template_key: Optional[str] = None
    template_data: Optional[Dict[str, Any]] = None
    subject: Optional[str] = None
    message_body: Optional[str] = None
    priority: Priority = Priority.NORMAL
    scheduled_for: Optional[datetime] = None
    
    @validator("channels")
    def validate_channels(cls, v):
        if not v:
            raise ValueError("At least one channel must be specified")
        return v

class BulkNotificationSend(BaseModel):
    user_ids: List[int]
    notification_type: NotificationType
    channels: List[NotificationChannel]
    template_key: Optional[str] = None
    template_data: Optional[Dict[str, Any]] = None
    priority: Priority = Priority.NORMAL
    scheduled_for: Optional[datetime] = None
    
    @validator("user_ids")
    def validate_user_ids(cls, v):
        if not v:
            raise ValueError("At least one user ID must be specified")
        return v

class NotificationResponse(BaseModel):
    notification_id: str
    user_id: int
    notification_type: NotificationType
    channels_sent: List[Dict[str, Any]]
    status: str
    created_at: datetime

class NotificationStatus(BaseModel):
    notification_id: int
    user_id: int
    notification_type: str
    channel: str
    recipient: str
    status: str
    created_at: datetime
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    error_message: Optional[str] = None

class NotificationStats(BaseModel):
    total_sent: int
    total_delivered: int
    total_failed: int
    delivery_rate: float
    channels_breakdown: Dict[str, Dict[str, int]]

# Legacy schema for backward compatibility
class LegacyNotificationSend(BaseModel):
    recipient: str
    channel: str
    templateId: str
    data: Dict[str, Any]

class LegacyNotificationResponse(BaseModel):
    job_id: str
    status: str
