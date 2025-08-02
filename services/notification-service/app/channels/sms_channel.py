from .base import BaseChannel
from app.services.sms_service import SMSService
import logging

logger = logging.getLogger(__name__)

class SMSChannel(BaseChannel):
    def __init__(self):
        self.sms_service = SMSService()
    
    async def send(self, recipient: str, message: dict):
        """Send SMS notification"""
        try:
            # Extract message content
            text_message = message.get("message", message.get("body", ""))
            
            # Remove HTML tags if present (SMS is plain text)
            import re
            text_message = re.sub(r'<[^>]+>', '', text_message)
            
            result = await self.sms_service.send_sms(
                to_number=recipient,
                message=text_message
            )
            
            if result["success"]:
                logger.info(f"SMS sent to {recipient}")
            else:
                logger.error(f"Failed to send SMS to {recipient}: {result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"SMS channel error for {recipient}: {e}")
            raise
