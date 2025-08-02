import logging
import asyncio
from .base import BaseChannel
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)

class EmailChannel(BaseChannel):
    def __init__(self):
        self.email_service = EmailService()
    
    async def send(self, recipient: str, message: dict):
        """Send email notification"""
        try:
            subject = message.get("subject", "Notification")
            body = message.get("message", message.get("body", ""))
            is_html = message.get("is_html", True)
            
            result = await self.email_service.send_email(
                to_email=recipient,
                subject=subject,
                body=body,
                is_html=is_html
            )
            
            if result["success"]:
                logger.info(f"Email sent to {recipient}")
            else:
                logger.error(f"Failed to send email to {recipient}: {result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Email channel error for {recipient}: {e}")
            raise