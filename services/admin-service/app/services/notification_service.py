from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json
import logging

from app.models.notification import (
    Notification, NotificationTemplate, UserNotificationPreference,
    NotificationType, NotificationStatus
)
from app.models.user import User
from app.core.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class NotificationService:
    def __init__(self, db: Session):
        self.db = db
    
    async def send_notification(
        self,
        user_id: Optional[int],
        notification_type: NotificationType,
        title: str,
        message: str,
        category: str = "general",
        action_url: Optional[str] = None,
        recipient_email: Optional[str] = None,
        recipient_phone: Optional[str] = None,
        priority: int = 1,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Notification:
        """Send a notification to a user"""
        
        # Get user preferences if user_id is provided
        preferences = None
        if user_id:
            preferences = self.db.query(UserNotificationPreference).filter(
                and_(
                    UserNotificationPreference.user_id == user_id,
                    UserNotificationPreference.category == category
                )
            ).first()
        
        # Create notification record
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            action_url=action_url,
            recipient_email=recipient_email,
            recipient_phone=recipient_phone,
            category=category,
            priority=priority,
            metadata=json.dumps(metadata) if metadata else None,
            status=NotificationStatus.PENDING
        )
        
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        
        # Send the notification based on type and preferences
        try:
            if notification_type == NotificationType.EMAIL:
                if not preferences or preferences.email_enabled:
                    await self._send_email_notification(notification)
            elif notification_type == NotificationType.SMS:
                if not preferences or preferences.sms_enabled:
                    await self._send_sms_notification(notification)
            elif notification_type == NotificationType.PUSH:
                if not preferences or preferences.push_enabled:
                    await self._send_push_notification(notification)
            elif notification_type == NotificationType.IN_APP:
                if not preferences or preferences.in_app_enabled:
                    await self._send_in_app_notification(notification)
            
            notification.status = NotificationStatus.SENT
            notification.sent_at = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Failed to send notification {notification.id}: {str(e)}")
            notification.status = NotificationStatus.FAILED
            notification.failure_reason = str(e)
        
        self.db.commit()
        return notification
    
    async def send_bulk_notification(
        self,
        user_ids: List[int],
        notification_type: NotificationType,
        title: str,
        message: str,
        category: str = "general",
        action_url: Optional[str] = None,
        priority: int = 1,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Notification]:
        """Send notification to multiple users"""
        
        notifications = []
        for user_id in user_ids:
            # Get user's email and phone for the notification
            user = self.db.query(User).filter(User.id == user_id).first()
            if user:
                notification = await self.send_notification(
                    user_id=user_id,
                    notification_type=notification_type,
                    title=title,
                    message=message,
                    category=category,
                    action_url=action_url,
                    recipient_email=user.email,
                    recipient_phone=user.phone,
                    priority=priority,
                    metadata=metadata
                )
                notifications.append(notification)
        
        return notifications
    
    async def send_system_notification(
        self,
        notification_type: NotificationType,
        title: str,
        message: str,
        target_criteria: Optional[Dict[str, Any]] = None,
        category: str = "system",
        action_url: Optional[str] = None,
        priority: int = 2,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Notification]:
        """Send system-wide notification based on criteria"""
        
        # Build user query based on criteria
        query = self.db.query(User).filter(User.is_active == True)
        
        if target_criteria:
            if "role" in target_criteria:
                query = query.filter(User.role == target_criteria["role"])
            if "is_verified" in target_criteria:
                query = query.filter(User.is_verified == target_criteria["is_verified"])
            if "created_after" in target_criteria:
                query = query.filter(User.created_at >= target_criteria["created_after"])
        
        users = query.all()
        
        notifications = []
        for user in users:
            notification = await self.send_notification(
                user_id=user.id,
                notification_type=notification_type,
                title=title,
                message=message,
                category=category,
                action_url=action_url,
                recipient_email=user.email,
                recipient_phone=user.phone,
                priority=priority,
                metadata=metadata
            )
            notifications.append(notification)
        
        return notifications
    
    async def get_user_notifications(
        self,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
        unread_only: bool = False
    ) -> List[Notification]:
        """Get notifications for a user"""
        
        query = self.db.query(Notification).filter(Notification.user_id == user_id)
        
        if unread_only:
            query = query.filter(Notification.read_at.is_(None))
        
        notifications = query.order_by(desc(Notification.created_at)).offset(offset).limit(limit).all()
        
        return notifications
    
    async def mark_notification_as_read(self, notification_id: int, user_id: int) -> bool:
        """Mark a notification as read"""
        
        notification = self.db.query(Notification).filter(
            and_(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        ).first()
        
        if not notification:
            return False
        
        notification.read_at = datetime.utcnow()
        self.db.commit()
        
        return True
    
    async def mark_all_notifications_as_read(self, user_id: int) -> int:
        """Mark all notifications as read for a user"""
        
        count = self.db.query(Notification).filter(
            and_(
                Notification.user_id == user_id,
                Notification.read_at.is_(None)
            )
        ).update({"read_at": datetime.utcnow()})
        
        self.db.commit()
        return count
    
    async def get_unread_count(self, user_id: int) -> int:
        """Get count of unread notifications for a user"""
        
        return self.db.query(Notification).filter(
            and_(
                Notification.user_id == user_id,
                Notification.read_at.is_(None)
            )
        ).count()
    
    # Template management
    async def create_template(
        self,
        name: str,
        notification_type: NotificationType,
        category: str,
        subject_template: Optional[str],
        body_template: str,
        is_system: bool = False
    ) -> NotificationTemplate:
        """Create a notification template"""
        
        # Check if template with same name exists
        existing = self.db.query(NotificationTemplate).filter(
            NotificationTemplate.name == name
        ).first()
        
        if existing:
            raise ValueError(f"Template with name '{name}' already exists")
        
        template = NotificationTemplate(
            name=name,
            type=notification_type,
            category=category,
            subject_template=subject_template,
            body_template=body_template,
            is_system=is_system,
            is_active=True
        )
        
        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)
        
        return template
    
    async def send_template_notification(
        self,
        template_name: str,
        user_id: Optional[int],
        template_data: Dict[str, Any],
        recipient_email: Optional[str] = None,
        recipient_phone: Optional[str] = None,
        action_url: Optional[str] = None
    ) -> Notification:
        """Send notification using a template"""
        
        template = self.db.query(NotificationTemplate).filter(
            and_(
                NotificationTemplate.name == template_name,
                NotificationTemplate.is_active == True
            )
        ).first()
        
        if not template:
            raise ValueError(f"Template '{template_name}' not found or inactive")
        
        # Render template
        try:
            title = template.subject_template.format(**template_data) if template.subject_template else ""
            message = template.body_template.format(**template_data)
        except KeyError as e:
            raise ValueError(f"Missing template variable: {e}")
        
        return await self.send_notification(
            user_id=user_id,
            notification_type=template.type,
            title=title,
            message=message,
            category=template.category,
            action_url=action_url,
            recipient_email=recipient_email,
            recipient_phone=recipient_phone
        )
    
    # Statistics
    async def get_notification_statistics(self, days: int = 30) -> Dict[str, Any]:
        """Get notification statistics"""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Total notifications
        total_notifications = self.db.query(Notification).filter(
            Notification.created_at >= start_date
        ).count()
        
        # Notifications by status
        status_stats = self.db.query(
            Notification.status, self.db.func.count(Notification.id)
        ).filter(
            Notification.created_at >= start_date
        ).group_by(Notification.status).all()
        
        # Notifications by type
        type_stats = self.db.query(
            Notification.type, self.db.func.count(Notification.id)
        ).filter(
            Notification.created_at >= start_date
        ).group_by(Notification.type).all()
        
        # Notifications by category
        category_stats = self.db.query(
            Notification.category, self.db.func.count(Notification.id)
        ).filter(
            Notification.created_at >= start_date
        ).group_by(Notification.category).all()
        
        return {
            "total_notifications": total_notifications,
            "notifications_by_status": {status.value: count for status, count in status_stats},
            "notifications_by_type": {ntype.value: count for ntype, count in type_stats},
            "notifications_by_category": {category: count for category, count in category_stats}
        }
    
    # Private methods for actual sending
    async def _send_email_notification(self, notification: Notification):
        """Send email notification"""
        # This would integrate with an email service like SendGrid, AWS SES, etc.
        logger.info(f"Sending email notification {notification.id} to {notification.recipient_email}")
        
        # Mock implementation - in production, integrate with actual email service
        # email_service = EmailService()
        # await email_service.send_email(
        #     to=notification.recipient_email,
        #     subject=notification.title,
        #     body=notification.message,
        #     html=True
        # )
        
        notification.delivered_at = datetime.utcnow()
    
    async def _send_sms_notification(self, notification: Notification):
        """Send SMS notification"""
        # This would integrate with an SMS service like Twilio, AWS SNS, etc.
        logger.info(f"Sending SMS notification {notification.id} to {notification.recipient_phone}")
        
        # Mock implementation - in production, integrate with actual SMS service
        # sms_service = SMSService()
        # await sms_service.send_sms(
        #     to=notification.recipient_phone,
        #     message=f"{notification.title}: {notification.message}"
        # )
        
        notification.delivered_at = datetime.utcnow()
    
    async def _send_push_notification(self, notification: Notification):
        """Send push notification"""
        # This would integrate with a push notification service like FCM, APNS, etc.
        logger.info(f"Sending push notification {notification.id} to user {notification.user_id}")
        
        # Mock implementation - in production, integrate with actual push service
        # push_service = PushNotificationService()
        # await push_service.send_push(
        #     user_id=notification.user_id,
        #     title=notification.title,
        #     body=notification.message,
        #     action_url=notification.action_url
        # )
        
        notification.delivered_at = datetime.utcnow()
    
    async def _send_in_app_notification(self, notification: Notification):
        """Send in-app notification"""
        # In-app notifications are just stored in the database and shown in the UI
        logger.info(f"Created in-app notification {notification.id} for user {notification.user_id}")
        notification.delivered_at = datetime.utcnow()
