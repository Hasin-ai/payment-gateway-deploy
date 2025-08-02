from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, or_
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

from app.models.user import User, UserActivity
from app.models.product import Product, ProductCategory
from app.models.order import Order, OrderItem, OrderStatus, PaymentStatus
from app.models.notification import Notification
from app.core.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db
    
    async def get_dashboard_analytics(self, period: str = "30d") -> Dict[str, Any]:
        """Get comprehensive analytics for admin dashboard"""
        
        # Calculate date range
        end_date = datetime.utcnow()
        if period == "24h":
            start_date = end_date - timedelta(hours=24)
        elif period == "7d":
            start_date = end_date - timedelta(days=7)
        elif period == "30d":
            start_date = end_date - timedelta(days=30)
        elif period == "90d":
            start_date = end_date - timedelta(days=90)
        elif period == "1y":
            start_date = end_date - timedelta(days=365)
        else:
            start_date = end_date - timedelta(days=30)
        
        # User analytics
        user_analytics = await self._get_user_analytics(start_date, end_date)
        
        # Product analytics
        product_analytics = await self._get_product_analytics(start_date, end_date)
        
        # Order analytics
        order_analytics = await self._get_order_analytics(start_date, end_date)
        
        # Revenue analytics
        revenue_analytics = await self._get_revenue_analytics(start_date, end_date)
        
        # Traffic analytics
        traffic_analytics = await self._get_traffic_analytics(start_date, end_date)
        
        return {
            "period": period,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "users": user_analytics,
            "products": product_analytics,
            "orders": order_analytics,
            "revenue": revenue_analytics,
            "traffic": traffic_analytics,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    async def _get_user_analytics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get user-related analytics"""
        
        # Total users
        total_users = self.db.query(User).count()
        
        # New users in period
        new_users = self.db.query(User).filter(
            User.created_at.between(start_date, end_date)
        ).count()
        
        # Active users in period (users with activity)
        active_users = self.db.query(User.id).filter(
            User.last_activity.between(start_date, end_date)
        ).distinct().count()
        
        # Verified users
        verified_users = self.db.query(User).filter(User.is_verified == True).count()
        
        # Users by role
        users_by_role = self.db.query(
            User.role, func.count(User.id)
        ).group_by(User.role).all()
        
        # Users by status
        users_by_status = self.db.query(
            User.status, func.count(User.id)
        ).group_by(User.status).all()
        
        # User registration trend (daily for last 30 days)
        registration_trend = []
        for i in range(30):
            day_start = (end_date - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_registrations = self.db.query(User).filter(
                User.created_at.between(day_start, day_end)
            ).count()
            
            registration_trend.append({
                "date": day_start.date().isoformat(),
                "count": day_registrations
            })
        
        registration_trend.reverse()
        
        return {
            "total_users": total_users,
            "new_users": new_users,
            "active_users": active_users,
            "verified_users": verified_users,
            "users_by_role": {role.value: count for role, count in users_by_role},
            "users_by_status": {status.value: count for status, count in users_by_status},
            "registration_trend": registration_trend
        }
    
    async def _get_product_analytics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get product-related analytics"""
        
        # Total products
        total_products = self.db.query(Product).count()
        
        # Products by status
        products_by_status = self.db.query(
            Product.status, func.count(Product.id)
        ).group_by(Product.status).all()
        
        # Low stock products (less than 10 items)
        low_stock_products = self.db.query(Product).filter(
            and_(Product.inventory_quantity < 10, Product.track_quantity == True)
        ).count()
        
        # Out of stock products
        out_of_stock_products = self.db.query(Product).filter(
            and_(Product.inventory_quantity == 0, Product.track_quantity == True)
        ).count()
        
        # Products by category
        products_by_category = self.db.query(
            ProductCategory.name, func.count(Product.id)
        ).join(Product, ProductCategory.id == Product.category_id, isouter=True).group_by(
            ProductCategory.id, ProductCategory.name
        ).all()
        
        # Most expensive products
        top_expensive_products = self.db.query(Product).order_by(
            desc(Product.price)
        ).limit(5).all()
        
        # Featured products
        featured_products_count = self.db.query(Product).filter(
            Product.is_featured == True
        ).count()
        
        return {
            "total_products": total_products,
            "products_by_status": {status.value: count for status, count in products_by_status},
            "low_stock_products": low_stock_products,
            "out_of_stock_products": out_of_stock_products,
            "featured_products": featured_products_count,
            "products_by_category": {name: count for name, count in products_by_category},
            "top_expensive_products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "price": float(p.price),
                    "sku": p.sku
                } for p in top_expensive_products
            ]
        }
    
    async def _get_order_analytics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get order-related analytics"""
        
        # Orders in period
        orders_in_period = self.db.query(Order).filter(
            Order.created_at.between(start_date, end_date)
        )
        
        total_orders = orders_in_period.count()
        
        # Orders by status
        orders_by_status = self.db.query(
            Order.status, func.count(Order.id)
        ).filter(Order.created_at.between(start_date, end_date)).group_by(Order.status).all()
        
        # Orders by payment status
        orders_by_payment_status = self.db.query(
            Order.payment_status, func.count(Order.id)
        ).filter(Order.created_at.between(start_date, end_date)).group_by(Order.payment_status).all()
        
        # Average order value
        avg_order_value = self.db.query(
            func.avg(Order.total_amount)
        ).filter(Order.created_at.between(start_date, end_date)).scalar()
        
        # Total revenue
        total_revenue = self.db.query(
            func.sum(Order.total_amount)
        ).filter(
            and_(
                Order.created_at.between(start_date, end_date),
                Order.payment_status == PaymentStatus.PAID
            )
        ).scalar()
        
        # Order trend (daily for last 30 days)
        order_trend = []
        for i in range(30):
            day_start = (end_date - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_orders = self.db.query(Order).filter(
                Order.created_at.between(day_start, day_end)
            ).count()
            
            day_revenue = self.db.query(
                func.sum(Order.total_amount)
            ).filter(
                and_(
                    Order.created_at.between(day_start, day_end),
                    Order.payment_status == PaymentStatus.PAID
                )
            ).scalar() or 0
            
            order_trend.append({
                "date": day_start.date().isoformat(),
                "orders": day_orders,
                "revenue": float(day_revenue)
            })
        
        order_trend.reverse()
        
        return {
            "total_orders": total_orders,
            "orders_by_status": {status.value: count for status, count in orders_by_status},
            "orders_by_payment_status": {status.value: count for status, count in orders_by_payment_status},
            "average_order_value": float(avg_order_value) if avg_order_value else 0,
            "total_revenue": float(total_revenue) if total_revenue else 0,
            "order_trend": order_trend
        }
    
    async def _get_revenue_analytics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get revenue-related analytics"""
        
        # Total revenue in period
        total_revenue = self.db.query(
            func.sum(Order.total_amount)
        ).filter(
            and_(
                Order.created_at.between(start_date, end_date),
                Order.payment_status == PaymentStatus.PAID
            )
        ).scalar() or 0
        
        # Revenue by payment method
        revenue_by_payment_method = self.db.query(
            Order.payment_method, func.sum(Order.total_amount)
        ).filter(
            and_(
                Order.created_at.between(start_date, end_date),
                Order.payment_status == PaymentStatus.PAID
            )
        ).group_by(Order.payment_method).all()
        
        # Monthly revenue comparison
        current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
        last_month_end = current_month_start
        
        current_month_revenue = self.db.query(
            func.sum(Order.total_amount)
        ).filter(
            and_(
                Order.created_at >= current_month_start,
                Order.payment_status == PaymentStatus.PAID
            )
        ).scalar() or 0
        
        last_month_revenue = self.db.query(
            func.sum(Order.total_amount)
        ).filter(
            and_(
                Order.created_at.between(last_month_start, last_month_end),
                Order.payment_status == PaymentStatus.PAID
            )
        ).scalar() or 0
        
        # Revenue growth
        if last_month_revenue > 0:
            revenue_growth = ((current_month_revenue - last_month_revenue) / last_month_revenue) * 100
        else:
            revenue_growth = 100 if current_month_revenue > 0 else 0
        
        return {
            "total_revenue": float(total_revenue),
            "current_month_revenue": float(current_month_revenue),
            "last_month_revenue": float(last_month_revenue),
            "revenue_growth": revenue_growth,
            "revenue_by_payment_method": {method: float(amount) for method, amount in revenue_by_payment_method}
        }
    
    async def _get_traffic_analytics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get traffic-related analytics"""
        
        # User activities in period
        total_activities = self.db.query(UserActivity).filter(
            UserActivity.created_at.between(start_date, end_date)
        ).count()
        
        # Activities by type
        activities_by_type = self.db.query(
            UserActivity.activity_type, func.count(UserActivity.id)
        ).filter(
            UserActivity.created_at.between(start_date, end_date)
        ).group_by(UserActivity.activity_type).all()
        
        # Unique visitors (unique users with activity)
        unique_visitors = self.db.query(UserActivity.user_id).filter(
            UserActivity.created_at.between(start_date, end_date)
        ).distinct().count()
        
        # Activity trend (daily for last 30 days)
        activity_trend = []
        for i in range(30):
            day_start = (end_date - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_activities = self.db.query(UserActivity).filter(
                UserActivity.created_at.between(day_start, day_end)
            ).count()
            
            day_unique_users = self.db.query(UserActivity.user_id).filter(
                UserActivity.created_at.between(day_start, day_end)
            ).distinct().count()
            
            activity_trend.append({
                "date": day_start.date().isoformat(),
                "activities": day_activities,
                "unique_users": day_unique_users
            })
        
        activity_trend.reverse()
        
        return {
            "total_activities": total_activities,
            "unique_visitors": unique_visitors,
            "activities_by_type": {activity_type: count for activity_type, count in activities_by_type},
            "activity_trend": activity_trend
        }
    
    async def get_top_performing_products(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top performing products by sales"""
        
        # Top products by quantity sold
        top_products = self.db.query(
            Product.id,
            Product.name,
            Product.sku,
            Product.price,
            func.sum(OrderItem.quantity).label('total_sold'),
            func.sum(OrderItem.total_price).label('total_revenue')
        ).join(OrderItem, Product.id == OrderItem.product_id).join(
            Order, OrderItem.order_id == Order.id
        ).filter(
            Order.payment_status == PaymentStatus.PAID
        ).group_by(
            Product.id, Product.name, Product.sku, Product.price
        ).order_by(
            desc('total_sold')
        ).limit(limit).all()
        
        return [
            {
                "id": product.id,
                "name": product.name,
                "sku": product.sku,
                "price": float(product.price),
                "total_sold": product.total_sold,
                "total_revenue": float(product.total_revenue)
            }
            for product in top_products
        ]
    
    async def get_customer_insights(self) -> Dict[str, Any]:
        """Get customer behavior insights"""
        
        # Customer lifetime value
        customer_ltv = self.db.query(
            User.id,
            User.email,
            func.sum(Order.total_amount).label('lifetime_value'),
            func.count(Order.id).label('order_count')
        ).join(Order, User.id == Order.user_id).filter(
            Order.payment_status == PaymentStatus.PAID
        ).group_by(User.id, User.email).order_by(
            desc('lifetime_value')
        ).limit(10).all()
        
        # Average order frequency
        avg_order_frequency = self.db.query(
            func.avg(
                func.extract('epoch', func.max(Order.created_at) - func.min(Order.created_at)) / 86400
            )
        ).join(User, Order.user_id == User.id).group_by(User.id).scalar()
        
        # Repeat customer rate
        total_customers = self.db.query(Order.user_id).filter(
            Order.user_id.isnot(None)
        ).distinct().count()
        
        repeat_customers = self.db.query(Order.user_id).filter(
            Order.user_id.isnot(None)
        ).group_by(Order.user_id).having(
            func.count(Order.id) > 1
        ).count()
        
        repeat_customer_rate = (repeat_customers / total_customers * 100) if total_customers > 0 else 0
        
        return {
            "top_customers": [
                {
                    "user_id": customer.id,
                    "email": customer.email,
                    "lifetime_value": float(customer.lifetime_value),
                    "order_count": customer.order_count
                }
                for customer in customer_ltv
            ],
            "average_order_frequency_days": avg_order_frequency or 0,
            "repeat_customer_rate": repeat_customer_rate,
            "total_customers": total_customers,
            "repeat_customers": repeat_customers
        }
