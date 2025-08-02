import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_send_notification():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/api/v1/notifications", json={
            "recipient": "test@example.com",
            "channel": "email",
            "templateId": "user.welcome",
            "data": {
                "name": "Test User"
            }
        })
    assert response.status_code == 202
    assert "job_id" in response.json()
    assert response.json()["status"] == "QUEUED"

@pytest.mark.asyncio
async def test_send_notification_invalid_payload():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/api/v1/notifications", json={
            "recipient": "test@example.com",
            "channel": "email",
            "data": {
                "name": "Test User"
            }
        })
    assert response.status_code == 400