import uuid
from fastapi import APIRouter, status, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.queue import queue
from app.services.notification_service import NotificationService
from app.schemas.notification import (
    NotificationSend, NotificationResponse, BulkNotificationSend,
    LegacyNotificationSend, LegacyNotificationResponse, NotificationStats
)
from app.utils.response import SuccessResponse
from app.utils.auth import get_current_service

router = APIRouter()

@router.post("/notifications/send", response_model=SuccessResponse[NotificationResponse])
async def send_notification(
    notification_data: NotificationSend,
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Send notification to user via specified channels"""
    try:
        notification_service = NotificationService(db)
        result = await notification_service.send_notification(notification_data)
        
        return SuccessResponse(
            message="Notification queued successfully",
            data=result
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send notification: {str(e)}"
        )

@router.post("/notifications/bulk", response_model=SuccessResponse)
async def send_bulk_notification(
    bulk_data: BulkNotificationSend,
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Send bulk notifications to multiple users"""
    try:
        notification_service = NotificationService(db)
        result = await notification_service.send_bulk_notification(bulk_data)
        
        return SuccessResponse(
            message="Bulk notifications queued successfully",
            data=result
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send bulk notifications: {str(e)}"
        )

@router.get("/notifications/{notification_id}/status", response_model=SuccessResponse)
async def get_notification_status(
    notification_id: int,
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Get notification status by ID"""
    try:
        notification_service = NotificationService(db)
        notification = await notification_service.get_notification_status(notification_id)
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        return SuccessResponse(
            message="Notification status retrieved successfully",
            data=notification.to_dict()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notification status"
        )

@router.get("/notifications/user/{user_id}/history", response_model=SuccessResponse)
async def get_user_notification_history(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    notification_type: Optional[str] = None,
    channel: Optional[str] = None,
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Get user's notification history"""
    try:
        notification_service = NotificationService(db)
        notifications, total = await notification_service.get_user_notification_history(
            user_id=user_id,
            page=page,
            size=size,
            notification_type=notification_type,
            channel=channel
        )
        
        return SuccessResponse(
            message="Notification history retrieved successfully",
            data={
                "notifications": [n.to_dict() for n in notifications],
                "total": total,
                "page": page,
                "size": size,
                "total_pages": (total + size - 1) // size
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notification history"
        )

@router.get("/notifications/stats", response_model=SuccessResponse[NotificationStats])
async def get_notification_stats(
    start_date: datetime = Query(..., description="Start date for stats"),
    end_date: datetime = Query(..., description="End date for stats"),
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Get notification delivery statistics"""
    try:
        notification_service = NotificationService(db)
        stats = await notification_service.get_notification_stats(start_date, end_date)
        
        return SuccessResponse(
            message="Notification statistics retrieved successfully",
            data=stats
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notification statistics"
        )

@router.post("/notifications/{notification_id}/retry", response_model=SuccessResponse)
async def retry_notification(
    notification_id: int,
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Retry a failed notification"""
    try:
        notification_service = NotificationService(db)
        result = await notification_service.retry_notification(notification_id)
        
        return SuccessResponse(
            message="Notification retry queued successfully",
            data=result
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retry notification"
        )

@router.delete("/notifications/{notification_id}", response_model=SuccessResponse)
async def cancel_notification(
    notification_id: int,
    current_service = Depends(get_current_service),
    db: Session = Depends(get_db)
):
    """Cancel a queued notification"""
    try:
        notification_service = NotificationService(db)
        result = await notification_service.cancel_notification(notification_id)
        
        return SuccessResponse(
            message="Notification cancelled successfully",
            data=result
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel notification"
        )

# Legacy endpoint for backward compatibility
@router.post("/notifications", response_model=LegacyNotificationResponse, status_code=status.HTTP_202_ACCEPTED)
async def send_notification_legacy(notification: LegacyNotificationSend):
    """
    Legacy endpoint: Accepts a notification request, adds it to the queue, and returns a job ID.
    This endpoint is maintained for backward compatibility.
    """
    job_id = str(uuid.uuid4())
    
    # Basic validation
    if not notification.recipient or not notification.channel or not notification.templateId:
        raise HTTPException(status_code=400, detail="Recipient, channel, and templateId are required.")

    job = {
        "job_id": job_id,
        "notification": notification.dict()
    }
    
    await queue.put(job)
    
    return LegacyNotificationResponse(job_id=job_id, status="QUEUED")
