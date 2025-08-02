from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, JSON, Enum
from sqlalchemy.sql import func
from datetime import datetime
import enum

from app.core.database import Base

class QueueStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class Priority(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"

class NotificationQueue(Base):
    __tablename__ = "notification_queue"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    notification_type = Column(String(50), nullable=False, index=True)
    
    # Queue management
    priority = Column(Enum(Priority), default=Priority.NORMAL, nullable=False, index=True)
    status = Column(Enum(QueueStatus), default=QueueStatus.QUEUED, nullable=False, index=True)
    
    # Channel and delivery info
    channel = Column(String(20), nullable=False)  # email, sms, push
    recipient = Column(String(255), nullable=False)
    
    # Content
    subject = Column(String(255), nullable=True)  # for emails
    message_body = Column(Text, nullable=True)
    template_key = Column(String(100), nullable=True)
    template_data = Column(JSON, nullable=True)
    
    # Processing info
    processing_attempts = Column(Integer, default=0)
    max_processing_attempts = Column(Integer, default=3)
    last_attempt_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Scheduling
    scheduled_for = Column(DateTime(timezone=True), server_default=func.now())
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<NotificationQueue(id={self.id}, user_id={self.user_id}, status={self.status})>"
    
    def to_dict(self):
        """Convert queue item to dictionary"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "notification_type": self.notification_type,
            "priority": self.priority.value if self.priority else None,
            "status": self.status.value if self.status else None,
            "channel": self.channel,
            "recipient": self.recipient,
            "subject": self.subject,
            "processing_attempts": self.processing_attempts,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "scheduled_for": self.scheduled_for.isoformat() if self.scheduled_for else None
        }
