from .base import BaseChannel
from app.services.push_service import PushNotificationService
import logging

logger = logging.getLogger(__name__)

class PushChannel(BaseChannel):
    def __init__(self):
        self.push_service = PushNotificationService()
    
    async def send(self, recipient: str, message: dict):
        """Send push notification"""
        try:
            title = message.get("subject", "Notification")
            body = message.get("message", message.get("body", ""))
            data = message.get("data", {})
            
            result = await self.push_service.send_push_notification(
                device_token=recipient,
                title=title,
                body=body,
                data=data
            )
            
            if result["success"]:
                logger.info(f"Push notification sent to {recipient}")
            else:
                logger.error(f"Failed to send push notification to {recipient}: {result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Push channel error for {recipient}: {e}")
            raise
