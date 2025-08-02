from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional, List

from app.core.database import get_db
from app.services.user_service import UserService
from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse, UserDetailResponse, UserListResponse,
    UserStatusUpdate, UserRoleUpdate, LoginRequest, LoginResponse,
    PasswordChangeRequest, UserActivityResponse, UserSessionResponse,
    NotificationPreferenceUpdate, NotificationPreferenceResponse
)
from app.models.user import UserRole, UserStatus
from app.utils.auth import require_admin, require_super_admin, get_current_user
from app.utils.response import SuccessResponse, ErrorResponse

router = APIRouter()

@router.post("/", response_model=SuccessResponse[UserResponse])
async def create_user(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new user (Admin only)"""
    user_service = UserService(db)
    try:
        user = await user_service.create_user(user_data, created_by_admin=True)
        
        # TODO: Send welcome email in background
        # background_tasks.add_task(send_welcome_email, user.email, user.username)
        
        return SuccessResponse(
            message="User created successfully",
            data=user
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=SuccessResponse[UserListResponse])
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    role: Optional[UserRole] = Query(None),
    status: Optional[UserStatus] = Query(None),
    is_active: Optional[bool] = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """List all users with filtering and pagination"""
    user_service = UserService(db)
    try:
        users = await user_service.list_users(
            page=page,
            page_size=page_size,
            search=search,
            role=role,
            status=status,
            is_active=is_active,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return SuccessResponse(
            message="Users retrieved successfully",
            data=users
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve users: {str(e)}")

@router.get("/{user_id}", response_model=SuccessResponse[UserDetailResponse])
async def get_user(
    user_id: int,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user details by ID"""
    user_service = UserService(db)
    user = await user_service.get_user_by_id(user_id, include_sensitive=True)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return SuccessResponse(
        message="User details retrieved successfully",
        data=user
    )

@router.put("/{user_id}", response_model=SuccessResponse[UserResponse])
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update user information"""
    user_service = UserService(db)
    try:
        user = await user_service.update_user(user_id, user_data, updated_by_admin=True)
        return SuccessResponse(
            message="User updated successfully",
            data=user
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/{user_id}/status", response_model=SuccessResponse[UserResponse])
async def update_user_status(
    user_id: int,
    status_update: UserStatusUpdate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update user status (activate, deactivate, suspend, etc.)"""
    user_service = UserService(db)
    try:
        user = await user_service.update_user_status(user_id, status_update, current_user.id)
        return SuccessResponse(
            message=f"User status updated: {status_update.action}",
            data=user
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/{user_id}/role", response_model=SuccessResponse[UserResponse])
async def update_user_role(
    user_id: int,
    role_update: UserRoleUpdate,
    current_user = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Update user role (Super Admin only)"""
    user_service = UserService(db)
    try:
        user = await user_service.update_user_role(user_id, role_update, current_user.id)
        return SuccessResponse(
            message=f"User role updated to {role_update.new_role}",
            data=user
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/login", response_model=SuccessResponse[LoginResponse])
async def login_user(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """Authenticate user and return access token"""
    user_service = UserService(db)
    try:
        login_response = await user_service.authenticate_user(login_data)
        if not login_response:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username/email or password"
            )
        
        return SuccessResponse(
            message="Login successful",
            data=login_response
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{user_id}/password", response_model=SuccessResponse[dict])
async def change_password(
    user_id: int,
    password_data: PasswordChangeRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change user password"""
    # Users can only change their own password, unless they're admin
    if current_user.id != user_id and current_user.role not in ["admin"]:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    user_service = UserService(db)
    try:
        success = await user_service.change_password(user_id, password_data)
        return SuccessResponse(
            message="Password changed successfully",
            data={"success": success}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{user_id}/activities", response_model=SuccessResponse[List[UserActivityResponse]])
async def get_user_activities(
    user_id: int,
    limit: int = Query(50, ge=1, le=200),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user activity history"""
    user_service = UserService(db)
    activities = await user_service.get_user_activities(user_id, limit)
    
    return SuccessResponse(
        message="User activities retrieved successfully",
        data=activities
    )

@router.get("/{user_id}/sessions", response_model=SuccessResponse[List[UserSessionResponse]])
async def get_user_sessions(
    user_id: int,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user active sessions"""
    user_service = UserService(db)
    sessions = await user_service.get_user_sessions(user_id)
    
    return SuccessResponse(
        message="User sessions retrieved successfully",
        data=sessions
    )

@router.put("/{user_id}/notification-preferences", response_model=SuccessResponse[List[NotificationPreferenceResponse]])
async def update_notification_preferences(
    user_id: int,
    preferences: List[NotificationPreferenceUpdate],
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user notification preferences"""
    # Users can only update their own preferences, unless they're admin
    if current_user.id != user_id and current_user.role not in ["admin"]:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    user_service = UserService(db)
    updated_prefs = await user_service.update_notification_preferences(user_id, preferences)
    
    return SuccessResponse(
        message="Notification preferences updated successfully",
        data=[NotificationPreferenceResponse.from_orm(pref) for pref in updated_prefs]
    )

@router.get("/statistics/overview", response_model=SuccessResponse[dict])
async def get_user_statistics(
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user statistics for dashboard"""
    user_service = UserService(db)
    stats = await user_service.get_user_statistics()
    
    return SuccessResponse(
        message="User statistics retrieved successfully",
        data=stats
    )

@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    current_user = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Delete user (Super Admin only) - Soft delete by deactivating"""
    user_service = UserService(db)
    try:
        # Instead of hard delete, we deactivate the user
        status_update = UserStatusUpdate(action="deactivate", reason="Account deleted by admin")
        user = await user_service.update_user_status(user_id, status_update, current_user.id)
        
        return SuccessResponse(
            message="User account deactivated successfully",
            data={"user_id": user_id, "status": "deactivated"}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))