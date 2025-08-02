import pytest
import asyncio
from unittest.mock import patch, MagicMock
from app.core.dispatcher import process_notifications
from app.core.queue import queue

@pytest.mark.asyncio
async def test_process_notifications():
    with patch("app.channels.email_channel.EmailChannel.send") as mock_send:
        job = {
            "job_id": "test_job_id",
            "notification": {
                "recipient": "test@example.com",
                "channel": "email",
                "templateId": "user.welcome",
                "data": {
                    "name": "Test User"
                }
            }
        }
        await queue.put(job)
        
        # Run the processor for a short time
        task = asyncio.create_task(process_notifications())
        await asyncio.sleep(0.1)
        task.cancel()
        
        mock_send.assert_called_once()

@pytest.mark.asyncio
async def test_process_notifications_invalid_channel():
    with patch("app.utils.logger.logger.error") as mock_logger:
        job = {
            "job_id": "test_job_id",
            "notification": {
                "recipient": "test@example.com",
                "channel": "invalid_channel",
                "templateId": "user.welcome",
                "data": {
                    "name": "Test User"
                }
            }
        }
        await queue.put(job)
        
        # Run the processor for a short time
        task = asyncio.create_task(process_notifications())
        await asyncio.sleep(0.1)
        task.cancel()
        
        mock_logger.assert_called_with("Invalid channel: invalid_channel")