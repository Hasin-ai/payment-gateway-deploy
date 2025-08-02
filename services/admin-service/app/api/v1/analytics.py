from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any

from app.core.database import get_db
from app.services.analytics_service import AnalyticsService
from app.utils.auth import require_admin
from app.utils.response import SuccessResponse

router = APIRouter()

@router.get("/dashboard", response_model=SuccessResponse[Dict[str, Any]])
async def get_dashboard_analytics(
    period: str = Query("30d", description="Time period: 24h, 7d, 30d, 90d, 1y"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get comprehensive analytics for admin dashboard"""
    analytics_service = AnalyticsService(db)
    
    try:
        analytics = await analytics_service.get_dashboard_analytics(period)
        return SuccessResponse(
            message="Dashboard analytics retrieved successfully",
            data=analytics
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve analytics: {str(e)}")

@router.get("/products/top-performing", response_model=SuccessResponse[list])
async def get_top_performing_products(
    limit: int = Query(10, ge=1, le=50),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get top performing products by sales"""
    analytics_service = AnalyticsService(db)
    
    try:
        top_products = await analytics_service.get_top_performing_products(limit)
        return SuccessResponse(
            message="Top performing products retrieved successfully",
            data=top_products
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve top products: {str(e)}")

@router.get("/customers/insights", response_model=SuccessResponse[Dict[str, Any]])
async def get_customer_insights(
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get customer behavior insights"""
    analytics_service = AnalyticsService(db)
    
    try:
        insights = await analytics_service.get_customer_insights()
        return SuccessResponse(
            message="Customer insights retrieved successfully",
            data=insights
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve customer insights: {str(e)}")

@router.get("/revenue/summary", response_model=SuccessResponse[Dict[str, Any]])
async def get_revenue_summary(
    period: str = Query("30d", description="Time period: 24h, 7d, 30d, 90d, 1y"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get revenue summary for specified period"""
    analytics_service = AnalyticsService(db)
    
    try:
        analytics = await analytics_service.get_dashboard_analytics(period)
        revenue_data = analytics.get("revenue", {})
        orders_data = analytics.get("orders", {})
        
        summary = {
            "period": period,
            "total_revenue": revenue_data.get("total_revenue", 0),
            "current_month_revenue": revenue_data.get("current_month_revenue", 0),
            "last_month_revenue": revenue_data.get("last_month_revenue", 0),
            "revenue_growth": revenue_data.get("revenue_growth", 0),
            "total_orders": orders_data.get("total_orders", 0),
            "average_order_value": orders_data.get("average_order_value", 0),
            "revenue_by_payment_method": revenue_data.get("revenue_by_payment_method", {}),
            "order_trend": orders_data.get("order_trend", [])
        }
        
        return SuccessResponse(
            message="Revenue summary retrieved successfully",
            data=summary
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve revenue summary: {str(e)}")

@router.get("/users/summary", response_model=SuccessResponse[Dict[str, Any]])
async def get_users_summary(
    period: str = Query("30d", description="Time period: 24h, 7d, 30d, 90d, 1y"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user analytics summary"""
    analytics_service = AnalyticsService(db)
    
    try:
        analytics = await analytics_service.get_dashboard_analytics(period)
        users_data = analytics.get("users", {})
        
        return SuccessResponse(
            message="User summary retrieved successfully",
            data=users_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve user summary: {str(e)}")

@router.get("/products/summary", response_model=SuccessResponse[Dict[str, Any]])
async def get_products_summary(
    period: str = Query("30d", description="Time period: 24h, 7d, 30d, 90d, 1y"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get product analytics summary"""
    analytics_service = AnalyticsService(db)
    
    try:
        analytics = await analytics_service.get_dashboard_analytics(period)
        products_data = analytics.get("products", {})
        
        return SuccessResponse(
            message="Product summary retrieved successfully",
            data=products_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve product summary: {str(e)}")

@router.get("/traffic/summary", response_model=SuccessResponse[Dict[str, Any]])
async def get_traffic_summary(
    period: str = Query("30d", description="Time period: 24h, 7d, 30d, 90d, 1y"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get traffic analytics summary"""
    analytics_service = AnalyticsService(db)
    
    try:
        analytics = await analytics_service.get_dashboard_analytics(period)
        traffic_data = analytics.get("traffic", {})
        
        return SuccessResponse(
            message="Traffic summary retrieved successfully",
            data=traffic_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve traffic summary: {str(e)}")

@router.get("/export", response_model=SuccessResponse[Dict[str, Any]])
async def export_analytics(
    period: str = Query("30d", description="Time period: 24h, 7d, 30d, 90d, 1y"),
    format: str = Query("json", description="Export format: json, csv, xlsx"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Export analytics data in specified format"""
    analytics_service = AnalyticsService(db)
    
    try:
        analytics = await analytics_service.get_dashboard_analytics(period)
        
        if format == "json":
            return SuccessResponse(
                message="Analytics exported successfully",
                data={
                    "format": "json",
                    "analytics": analytics,
                    "exported_at": analytics["generated_at"]
                }
            )
        elif format == "csv":
            # In a real implementation, you would generate a CSV file and return a download URL
            return SuccessResponse(
                message="CSV export initiated",
                data={
                    "format": "csv",
                    "status": "pending",
                    "download_url": "/api/v1/analytics/download/analytics.csv",
                    "expires_at": "2024-01-01T00:00:00Z"
                }
            )
        elif format == "xlsx":
            # In a real implementation, you would generate an Excel file and return a download URL
            return SuccessResponse(
                message="Excel export initiated",
                data={
                    "format": "xlsx",
                    "status": "pending",
                    "download_url": "/api/v1/analytics/download/analytics.xlsx",
                    "expires_at": "2024-01-01T00:00:00Z"
                }
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid format. Supported formats: json, csv, xlsx")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export analytics: {str(e)}")
