import pytest
from unittest.mock import patch, MagicMock
from app.channels.webhook_channel import WebhookChannel

@pytest.mark.asyncio
async def test_webhook_channel_send_success():
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value.status_code = 200
        channel = WebhookChannel()
        await channel.send("http://test.com", {"message": "test"})
        mock_post.assert_called_once_with("http://test.com", json={"message": "test"})

@pytest.mark.asyncio
async def test_webhook_channel_send_failure():
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.side_effect = Exception("Test Exception")
        channel = WebhookChannel()
        with pytest.raises(Exception):
            await channel.send("http://test.com", {"message": "test"})