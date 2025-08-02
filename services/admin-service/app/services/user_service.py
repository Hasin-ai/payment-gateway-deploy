from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, desc, asc
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import jwt
import secrets
import logging

from app.models.user import User, UserSession, UserActivity, UserRole, UserStatus
from app.models.notification import UserNotificationPreference
from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse, UserDetailResponse, UserListResponse,
    UserStatusUpdate, UserRoleUpdate, LoginRequest, LoginResponse,
    PasswordResetRequest, PasswordResetConfirm, PasswordChangeRequest,
    UserActivityResponse, UserSessionResponse, NotificationPreferenceUpdate
)
from app.core.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserService:
    def __init__(self, db: Session):
        self.db = db
    
    # User CRUD Operations
    async def create_user(self, user_data: UserCreate, created_by_admin: bool = False) -> UserResponse:
        """Create a new user"""
        # Check if user already exists
        existing_user = self.db.query(User).filter(
            or_(User.username == user_data.username, User.email == user_data.email)
        ).first()
        
        if existing_user:
            raise ValueError("User with this username or email already exists")
        
        # Hash password
        hashed_password = pwd_context.hash(user_data.password)
        
        # Create user
        user = User(
            username=user_data.username,
            email=user_data.email,
            password_hash=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            role=user_data.role,
            timezone=user_data.timezone,
            language=user_data.language,
            country=user_data.country,
            city=user_data.city,
            status=UserStatus.ACTIVE if created_by_admin else UserStatus.PENDING_VERIFICATION,
            is_verified=created_by_admin,
            is_email_verified=created_by_admin
        )
        
        # Generate email verification token if not created by admin
        if not created_by_admin:
            user.email_verification_token = secrets.token_urlsafe(32)
            user.email_verification_expires = datetime.utcnow() + timedelta(hours=24)
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        # Create default notification preferences
        await self._create_default_notification_preferences(user.id)
        
        # Log activity
        await self._log_user_activity(
            user.id, "user_created", 
            f"User account created {'by admin' if created_by_admin else 'via registration'}"
        )
        
        return UserResponse.from_orm(user)
    
    async def get_user_by_id(self, user_id: int, include_sensitive: bool = False) -> Optional[UserDetailResponse]:
        """Get user by ID"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        
        if include_sensitive:
            return UserDetailResponse.from_orm(user)
        else:
            return UserResponse.from_orm(user)
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(User.username == username).first()
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()
    
    async def update_user(self, user_id: int, user_data: UserUpdate, updated_by_admin: bool = False) -> UserResponse:
        """Update user information"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        # Update fields
        update_data = user_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(user)
        
        # Log activity
        await self._log_user_activity(
            user_id, "profile_updated", 
            f"Profile updated {'by admin' if updated_by_admin else 'by user'}"
        )
        
        return UserResponse.from_orm(user)
    
    async def list_users(
        self, 
        page: int = 1, 
        page_size: int = 20,
        search: Optional[str] = None,
        role: Optional[UserRole] = None,
        status: Optional[UserStatus] = None,
        is_active: Optional[bool] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> UserListResponse:
        """List users with pagination and filtering"""
        
        query = self.db.query(User)
        
        # Apply filters
        if search:
            search_filter = or_(
                User.username.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                User.first_name.ilike(f"%{search}%"),
                User.last_name.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        if role:
            query = query.filter(User.role == role)
        
        if status:
            query = query.filter(User.status == status)
        
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        # Apply sorting
        sort_field = getattr(User, sort_by, User.created_at)
        if sort_order == "desc":
            query = query.order_by(desc(sort_field))
        else:
            query = query.order_by(asc(sort_field))
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * page_size
        users = query.offset(offset).limit(page_size).all()
        
        total_pages = (total + page_size - 1) // page_size
        
        return UserListResponse(
            users=[UserResponse.from_orm(user) for user in users],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
    
    # User Status Management
    async def update_user_status(self, user_id: int, status_update: UserStatusUpdate, admin_id: int) -> UserResponse:
        """Update user status"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        action = status_update.action
        reason = status_update.reason or f"Action performed by admin"
        
        if action == "activate":
            user.is_active = True
            user.status = UserStatus.ACTIVE
        elif action == "deactivate":
            user.is_active = False
            user.status = UserStatus.INACTIVE
        elif action == "suspend":
            user.is_active = False
            user.status = UserStatus.SUSPENDED
        elif action == "verify_email":
            user.is_email_verified = True
            user.email_verification_token = None
            user.email_verification_expires = None
        elif action == "verify_phone":
            user.is_phone_verified = True
        elif action == "lock_account":
            user.account_locked_until = datetime.utcnow() + timedelta(hours=24)
        elif action == "unlock_account":
            user.account_locked_until = None
            user.failed_login_attempts = 0
        elif action == "reset_password":
            user.password_reset_token = secrets.token_urlsafe(32)
            user.password_reset_expires = datetime.utcnow() + timedelta(hours=2)
        
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(user)
        
        # Log activity
        await self._log_user_activity(
            user_id, f"status_{action}", 
            f"Status updated: {action}. Reason: {reason}"
        )
        
        return UserResponse.from_orm(user)
    
    async def update_user_role(self, user_id: int, role_update: UserRoleUpdate, admin_id: int) -> UserResponse:
        """Update user role"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        old_role = user.role
        user.role = role_update.new_role
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(user)
        
        # Log activity
        await self._log_user_activity(
            user_id, "role_changed", 
            f"Role changed from {old_role} to {role_update.new_role}. Reason: {role_update.reason or 'No reason provided'}"
        )
        
        return UserResponse.from_orm(user)
    
    # Authentication
    async def authenticate_user(self, login_data: LoginRequest) -> Optional[LoginResponse]:
        """Authenticate user and return access token"""
        # Find user by username or email
        user = self.db.query(User).filter(
            or_(User.username == login_data.username_or_email, User.email == login_data.username_or_email)
        ).first()
        
        if not user:
            return None
        
        # Check if account is locked
        if user.account_locked_until and user.account_locked_until > datetime.utcnow():
            raise ValueError(f"Account is locked until {user.account_locked_until}")
        
        # Verify password
        if not pwd_context.verify(login_data.password, user.password_hash):
            # Increment failed login attempts
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.account_locked_until = datetime.utcnow() + timedelta(hours=1)
            self.db.commit()
            return None
        
        # Check if user is active
        if not user.is_active:
            raise ValueError("Account is not active")
        
        # Reset failed login attempts
        user.failed_login_attempts = 0
        user.account_locked_until = None
        user.last_login = datetime.utcnow()
        user.last_activity = datetime.utcnow()
        
        self.db.commit()
        
        # Generate access token
        token_data = {"sub": str(user.id), "username": user.username, "role": user.role.value}
        expires_delta = timedelta(hours=settings.ADMIN_SESSION_TIMEOUT // 3600)
        expires = datetime.utcnow() + expires_delta
        token_data.update({"exp": expires})
        
        access_token = jwt.encode(token_data, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        
        # Log activity
        await self._log_user_activity(user.id, "login", f"User logged in successfully")
        
        return LoginResponse(
            access_token=access_token,
            expires_in=settings.ADMIN_SESSION_TIMEOUT,
            user=UserResponse.from_orm(user)
        )
    
    async def change_password(self, user_id: int, password_data: PasswordChangeRequest) -> bool:
        """Change user password"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        # Verify current password
        if not pwd_context.verify(password_data.current_password, user.password_hash):
            raise ValueError("Current password is incorrect")
        
        # Update password
        user.password_hash = pwd_context.hash(password_data.new_password)
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        # Log activity
        await self._log_user_activity(user_id, "password_changed", "Password changed successfully")
        
        return True
    
    # User Activity and Sessions
    async def get_user_activities(self, user_id: int, limit: int = 50) -> List[UserActivityResponse]:
        """Get user activity history"""
        activities = self.db.query(UserActivity).filter(
            UserActivity.user_id == user_id
        ).order_by(desc(UserActivity.created_at)).limit(limit).all()
        
        return [UserActivityResponse.from_orm(activity) for activity in activities]
    
    async def get_user_sessions(self, user_id: int) -> List[UserSessionResponse]:
        """Get user active sessions"""
        sessions = self.db.query(UserSession).filter(
            and_(
                UserSession.user_id == user_id,
                UserSession.is_active == True,
                UserSession.expires_at > datetime.utcnow()
            )
        ).order_by(desc(UserSession.last_activity)).all()
        
        return [UserSessionResponse.from_orm(session) for session in sessions]
    
    # Notification Preferences
    async def update_notification_preferences(
        self, 
        user_id: int, 
        preferences: List[NotificationPreferenceUpdate]
    ) -> List[UserNotificationPreference]:
        """Update user notification preferences"""
        for pref_data in preferences:
            existing_pref = self.db.query(UserNotificationPreference).filter(
                and_(
                    UserNotificationPreference.user_id == user_id,
                    UserNotificationPreference.category == pref_data.category
                )
            ).first()
            
            if existing_pref:
                existing_pref.email_enabled = pref_data.email_enabled
                existing_pref.sms_enabled = pref_data.sms_enabled
                existing_pref.push_enabled = pref_data.push_enabled
                existing_pref.in_app_enabled = pref_data.in_app_enabled
                existing_pref.updated_at = datetime.utcnow()
            else:
                new_pref = UserNotificationPreference(
                    user_id=user_id,
                    category=pref_data.category,
                    email_enabled=pref_data.email_enabled,
                    sms_enabled=pref_data.sms_enabled,
                    push_enabled=pref_data.push_enabled,
                    in_app_enabled=pref_data.in_app_enabled
                )
                self.db.add(new_pref)
        
        self.db.commit()
        
        # Return updated preferences
        return self.db.query(UserNotificationPreference).filter(
            UserNotificationPreference.user_id == user_id
        ).all()
    
    # Statistics
    async def get_user_statistics(self) -> Dict[str, Any]:
        """Get user statistics for dashboard"""
        total_users = self.db.query(User).count()
        active_users = self.db.query(User).filter(User.is_active == True).count()
        verified_users = self.db.query(User).filter(User.is_verified == True).count()
        
        # New registrations in the last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        new_registrations = self.db.query(User).filter(
            User.created_at >= thirty_days_ago
        ).count()
        
        # Users by role
        role_stats = self.db.query(
            User.role, func.count(User.id)
        ).group_by(User.role).all()
        
        # Users by status
        status_stats = self.db.query(
            User.status, func.count(User.id)
        ).group_by(User.status).all()
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "verified_users": verified_users,
            "new_registrations": new_registrations,
            "users_by_role": {role.value: count for role, count in role_stats},
            "users_by_status": {status.value: count for status, count in status_stats}
        }
    
    # Helper methods
    async def _create_default_notification_preferences(self, user_id: int):
        """Create default notification preferences for new user"""
        default_categories = ["order", "payment", "security", "marketing"]
        
        for category in default_categories:
            pref = UserNotificationPreference(
                user_id=user_id,
                category=category,
                email_enabled=True,
                sms_enabled=False,
                push_enabled=True,
                in_app_enabled=True
            )
            self.db.add(pref)
        
        self.db.commit()
    
    async def _log_user_activity(self, user_id: int, activity_type: str, description: str, 
                                ip_address: Optional[str] = None, user_agent: Optional[str] = None):
        """Log user activity"""
        activity = UserActivity(
            user_id=user_id,
            activity_type=activity_type,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(activity)
        self.db.commit()
