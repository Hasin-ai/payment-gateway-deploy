import firebase_admin
from firebase_admin import credentials, messaging
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)

class PushNotificationService:
    def __init__(self):
        self.initialized = False
        self._initialize_firebase()
    
    def _initialize_firebase(self):
        """Initialize Firebase Admin SDK"""
        try:
            if settings.FIREBASE_CREDENTIALS_PATH and settings.FIREBASE_PROJECT_ID:
                # Initialize with service account credentials
                cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                firebase_admin.initialize_app(cred, {
                    'projectId': settings.FIREBASE_PROJECT_ID,
                })
                self.initialized = True
                logger.info("Firebase initialized successfully")
            else:
                logger.warning("Firebase credentials not configured, push notifications will be mocked")
        except Exception as e:
            logger.error(f"Failed to initialize Firebase: {e}")
    
    async def send_push_notification(
        self, 
        device_token: str, 
        title: str, 
        body: str,
        data: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Send push notification to a single device"""
        try:
            if not self.initialized:
                return await self._send_mock_push(device_token, title, body)
            
            # Create message
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                ),
                data=data or {},
                token=device_token,
            )
            
            # Send message
            response = messaging.send(message)
            
            logger.info(f"Push notification sent to {device_token}")
            
            return {
                "success": True,
                "message_id": response,
                "recipient": device_token,
                "provider": "firebase",
                "sent_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to send push notification to {device_token}: {e}")
            return {
                "success": False,
                "error": str(e),
                "recipient": device_token,
                "provider": "firebase"
            }
    
    async def send_bulk_push_notifications(
        self,
        messages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Send bulk push notifications"""
        try:
            if not self.initialized:
                results = []
                for msg in messages:
                    result = await self._send_mock_push(
                        msg["token"], msg["title"], msg["body"]
                    )
                    results.append(result)
                
                successful_sends = sum(1 for r in results if r["success"])
                failed_sends = len(results) - successful_sends
                
                return {
                    "total_recipients": len(messages),
                    "successful_sends": successful_sends,
                    "failed_sends": failed_sends,
                    "results": results
                }
            
            # Create messages for Firebase
            firebase_messages = []
            for msg in messages:
                firebase_message = messaging.Message(
                    notification=messaging.Notification(
                        title=msg["title"],
                        body=msg["body"],
                    ),
                    data=msg.get("data", {}),
                    token=msg["token"],
                )
                firebase_messages.append(firebase_message)
            
            # Send batch
            response = messaging.send_all(firebase_messages)
            
            logger.info(f"Bulk push notifications sent: {response.success_count} successful, {response.failure_count} failed")
            
            results = []
            for i, result in enumerate(response.responses):
                if result.success:
                    results.append({
                        "success": True,
                        "message_id": result.message_id,
                        "recipient": messages[i]["token"],
                        "provider": "firebase"
                    })
                else:
                    results.append({
                        "success": False,
                        "error": str(result.exception),
                        "recipient": messages[i]["token"],
                        "provider": "firebase"
                    })
            
            return {
                "total_recipients": len(messages),
                "successful_sends": response.success_count,
                "failed_sends": response.failure_count,
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Failed to send bulk push notifications: {e}")
            return {
                "total_recipients": len(messages),
                "successful_sends": 0,
                "failed_sends": len(messages),
                "error": str(e)
            }
    
    async def _send_mock_push(
        self, 
        device_token: str, 
        title: str, 
        body: str
    ) -> Dict[str, Any]:
        """Mock push notification sending for development"""
        logger.info(f"MOCK PUSH to {device_token}: {title} - {body}")
        
        return {
            "success": True,
            "message_id": f"mock_push_{hash(device_token + title + body)}",
            "recipient": device_token,
            "provider": "mock",
            "sent_at": datetime.utcnow().isoformat()
        }
    
    def validate_device_token(self, device_token: str) -> bool:
        """Validate device token format"""
        # Basic validation - in production, you might want more sophisticated validation
        return bool(device_token and len(device_token) > 10)
