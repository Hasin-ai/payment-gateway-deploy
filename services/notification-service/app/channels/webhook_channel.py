import asyncio
import logging
import httpx
from .base import BaseChannel

logger = logging.getLogger(__name__)

class WebhookChannel(BaseChannel):
    async def send(self, recipient: str, message: dict):
        logger.info(f"Sending webhook to {recipient}...")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(recipient, json=message)
                response.raise_for_status()
                logger.info(f"Webhook to {recipient} sent successfully. Status: {response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Failed to send webhook to {recipient}: {e}")
            raise