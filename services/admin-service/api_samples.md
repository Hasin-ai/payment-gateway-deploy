# Admin Service API Samples

This document provides sample input and output for the endpoints in the Admin Service API.

## Dashboard API

### Get Dashboard Statistics

**Endpoint:** GET `/api/v1/admin/dashboard/stats`

**Parameters:**
- `period`: String (today, week, month, year)

**Sample Response:**
```json
{
  "period": "today",
  "date_range": {
    "start": "2023-06-15T00:00:00",
    "end": "2023-06-15T23:59:59"
  },
  "transactions": {
    "total_count": 120,
    "completed_count": 98,
    "pending_count": 15,
    "failed_count": 7,
    "total_volume_bdt": "532450.75",
    "total_volume_usd": "4875.25",
    "average_transaction_size_usd": "40.63"
  },
  "revenue": {
    "service_fees_bdt": "10649.02",
    "service_fees_usd": "97.51"
  },
  "users": {
    "new_registrations": 15,
    "active_users": 87,
    "verified_users": 72,
    "total_users": 456
  },
  "system_health": {
    "uptime_percentage": 99.98,
    "average_response_time_ms": 145,
    "error_rate_percentage": 0.12
  }
}
```

### Get Platform Metrics

**Endpoint:** GET `/api/v1/admin/dashboard/metrics`

**Sample Response:**
```json
{
  "total_processed_volume_bdt": "23456789.50",
  "total_processed_volume_usd": "214852.65",
  "success_rate_percentage": 97.8,
  "average_processing_time_minutes": 2.5,
  "most_popular_currencies": [
    {
      "currency_code": "USD",
      "transaction_count": 12450,
      "total_volume": "214852.65",
      "percentage_of_total": 45.6
    },
    {
      "currency_code": "BDT",
      "transaction_count": 10230,
      "total_volume": "23456789.50",
      "percentage_of_total": 32.8
    },
    {
      "currency_code": "EUR",
      "transaction_count": 5430,
      "total_volume": "153420.25",
      "percentage_of_total": 21.6
    }
  ],
  "top_recipients": [
    {
      "recipient_email": "business1@example.com",
      "transaction_count": 532,
      "total_amount_usd": "45632.75"
    },
    {
      "recipient_email": "business2@example.com",
      "transaction_count": 438,
      "total_amount_usd": "38756.80"
    },
    {
      "recipient_email": "business3@example.com",
      "transaction_count": 387,
      "total_amount_usd": "31245.95"
    }
  ]
}
```

### Get System Alerts

**Endpoint:** GET `/api/v1/admin/dashboard/alerts`

**Sample Response:**
```json
[
  {
    "id": 1,
    "type": "security",
    "severity": "high",
    "message": "Multiple failed login attempts detected from IP 192.168.1.123",
    "timestamp": "2023-06-15T14:35:22",
    "resolved": false
  },
  {
    "id": 2,
    "type": "performance",
    "severity": "medium",
    "message": "Transaction processing times increased by 25%",
    "timestamp": "2023-06-15T10:12:18",
    "resolved": true
  },
  {
    "id": 3,
    "type": "system",
    "severity": "low",
    "message": "Database storage usage at 75% capacity",
    "timestamp": "2023-06-15T08:45:30",
    "resolved": false
  }
]
```

## Settings API

### List All Settings

**Endpoint:** GET `/api/v1/admin/settings`

**Sample Response:**
```json
[
  {
    "id": 1,
    "setting_key": "payment.min_amount",
    "setting_value": "5",
    "setting_type": "number",
    "description": "Minimum transaction amount in USD",
    "is_encrypted": false,
    "created_at": "2023-05-01T10:00:00",
    "updated_at": "2023-05-01T10:00:00"
  },
  {
    "id": 2,
    "setting_key": "payment.max_amount",
    "setting_value": "10000",
    "setting_type": "number",
    "description": "Maximum transaction amount in USD",
    "is_encrypted": false,
    "created_at": "2023-05-01T10:00:00",
    "updated_at": "2023-05-15T14:30:00"
  },
  {
    "id": 3,
    "setting_key": "notification.email_enabled",
    "setting_value": "true",
    "setting_type": "boolean",
    "description": "Enable email notifications",
    "is_encrypted": false,
    "created_at": "2023-05-01T10:00:00",
    "updated_at": "2023-05-01T10:00:00"
  }
]
```

### Create Setting

**Endpoint:** POST `/api/v1/admin/settings`

**Sample Request:**
```json
{
  "setting_key": "security.max_login_attempts",
  "setting_value": "5",
  "setting_type": "number",
  "description": "Maximum number of failed login attempts before account lockout",
  "is_encrypted": false
}
```

**Sample Response:**
```json
{
  "id": 4,
  "setting_key": "security.max_login_attempts",
  "setting_value": "5",
  "setting_type": "number",
  "description": "Maximum number of failed login attempts before account lockout",
  "is_encrypted": false,
  "created_at": "2023-06-15T16:45:22",
  "updated_at": "2023-06-15T16:45:22"
}
```

### Update Setting

**Endpoint:** PUT `/api/v1/admin/settings/{setting_key}`

**Sample Request:**
```json
{
  "setting_value": "10",
  "description": "Updated: Maximum number of failed login attempts before account lockout"
}
```

**Sample Response:**
```json
{
  "id": 4,
  "setting_key": "security.max_login_attempts",
  "setting_value": "10",
  "setting_type": "number",
  "description": "Updated: Maximum number of failed login attempts before account lockout",
  "is_encrypted": false,
  "created_at": "2023-06-15T16:45:22",
  "updated_at": "2023-06-15T17:12:38"
}
```

## User Management API

### List Users

**Endpoint:** GET `/api/v1/admin/users`

**Sample Response:**
```json
{
  "users": [
    {
      "id": 1,
      "username": "john_doe",
      "email": "john.doe@example.com",
      "role": "user",
      "is_active": true,
      "is_verified": true,
      "created_at": "2023-03-15T09:30:00",
      "last_login": "2023-06-14T18:22:45"
    },
    {
      "id": 2,
      "username": "jane_smith",
      "email": "jane.smith@example.com",
      "role": "admin",
      "is_active": true,
      "is_verified": true,
      "created_at": "2023-03-16T10:15:00",
      "last_login": "2023-06-15T09:45:12"
    }
  ],
  "total": 2,
  "page": 1,
  "page_size": 10
}
```

### Update User Status

**Endpoint:** PUT `/api/v1/admin/users/{user_id}/status`

**Sample Request:**
```json
{
  "action": "deactivate",
  "reason": "Suspicious activity detected on account"
}
```

**Sample Response:**
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john.doe@example.com",
  "role": "user",
  "is_active": false,
  "is_verified": true,
  "status_updated_at": "2023-06-15T17:30:45",
  "status_updated_by": "admin@paymentgateway.com"
}
```

## Reports API

### Generate Report

**Endpoint:** POST `/api/v1/admin/reports/generate`

**Sample Request:**
```json
{
  "report_type": "transaction_summary",
  "start_date": "2023-06-01",
  "end_date": "2023-06-15",
  "filters": {
    "status": "completed",
    "payment_method": "paypal"
  },
  "format": "csv"
}
```

**Sample Response:**
```json
{
  "report_id": "report-2023-06-15-1234",
  "report_type": "transaction_summary",
  "status": "processing",
  "estimated_completion_time": "2023-06-15T17:40:00",
  "download_url": null
}
```

**Sample Follow-up Response (after completion):**
```json
{
  "report_id": "report-2023-06-15-1234",
  "report_type": "transaction_summary",
  "status": "completed",
  "completion_time": "2023-06-15T17:38:22",
  "download_url": "https://api.paymentgateway.com/reports/download/report-2023-06-15-1234.csv",
  "expires_at": "2023-06-22T17:38:22"
}
```

## Authentication

All endpoints (except health check and root) require authentication via Bearer Token. Include an `Authorization` header with the value `Bearer {token}` in all requests.

**Example:**
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

## Product Management API

### List Products

**Endpoint:** GET `/api/v1/admin/products`

**Parameters:**
- `page`: Integer (default: 1)
- `page_size`: Integer (default: 20, max: 100)
- `search`: String (search in name, description, SKU)
- `category_id`: Integer (filter by category)
- `status`: String (active, inactive, out_of_stock, discontinued)
- `is_featured`: Boolean
- `min_price`: Float
- `max_price`: Float
- `in_stock`: Boolean
- `sort_by`: String (name, price, created_at, updated_at, inventory_quantity)
- `sort_order`: String (asc, desc)

**Sample Response:**
```json
{
  "success": true,
  "message": "Products retrieved successfully",
  "data": {
    "products": [
      {
        "id": 1,
        "name": "Premium Wireless Headphones",
        "slug": "premium-wireless-headphones",
        "description": "High-quality wireless headphones with noise cancellation",
        "short_description": "Premium wireless headphones",
        "sku": "PWH-001",
        "price": "199.99",
        "compare_price": "299.99",
        "cost_price": "120.00",
        "inventory_quantity": 50,
        "track_quantity": true,
        "continue_selling_when_out_of_stock": false,
        "weight": "0.35",
        "status": "active",
        "is_featured": true,
        "is_digital": false,
        "requires_shipping": true,
        "featured_image": "/uploads/products/pwh-001-main.jpg",
        "category_id": 1,
        "created_at": "2023-06-15T10:00:00",
        "updated_at": "2023-06-15T10:00:00",
        "category": {
          "id": 1,
          "name": "Electronics",
          "slug": "electronics"
        }
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  }
}
```

### Create Product

**Endpoint:** POST `/api/v1/admin/products`

**Sample Request:**
```json
{
  "name": "Smart Watch Pro",
  "slug": "smart-watch-pro",
  "description": "Advanced smartwatch with health monitoring",
  "short_description": "Smart watch with health features",
  "sku": "SWP-001",
  "price": 299.99,
  "compare_price": 399.99,
  "cost_price": 180.00,
  "inventory_quantity": 25,
  "track_quantity": true,
  "weight": 0.08,
  "status": "active",
  "is_featured": true,
  "is_digital": false,
  "requires_shipping": true,
  "category_id": 1,
  "meta_title": "Smart Watch Pro - Advanced Health Monitoring",
  "meta_description": "Get the latest smart watch with advanced health monitoring features"
}
```

### Update Inventory

**Endpoint:** PUT `/api/v1/admin/products/{product_id}/inventory`

**Sample Request:**
```json
{
  "quantity": 75,
  "reason": "Stock replenishment from supplier"
}
```

## Analytics API

### Dashboard Analytics

**Endpoint:** GET `/api/v1/admin/analytics/dashboard`

**Parameters:**
- `period`: String (24h, 7d, 30d, 90d, 1y)

**Sample Response:**
```json
{
  "success": true,
  "message": "Dashboard analytics retrieved successfully",
  "data": {
    "period": "30d",
    "date_range": {
      "start": "2023-05-16T00:00:00",
      "end": "2023-06-15T23:59:59"
    },
    "users": {
      "total_users": 1250,
      "new_users": 85,
      "active_users": 420,
      "verified_users": 980,
      "users_by_role": {
        "user": 1180,
        "admin": 5,
        "merchant": 60,
        "support": 5
      },
      "registration_trend": [
        {"date": "2023-06-01", "count": 3},
        {"date": "2023-06-02", "count": 5},
        {"date": "2023-06-03", "count": 2}
      ]
    },
    "products": {
      "total_products": 450,
      "products_by_status": {
        "active": 380,
        "inactive": 25,
        "out_of_stock": 30,
        "discontinued": 15
      },
      "low_stock_products": 12,
      "featured_products": 25
    },
    "orders": {
      "total_orders": 320,
      "orders_by_status": {
        "pending": 15,
        "confirmed": 25,
        "processing": 40,
        "shipped": 85,
        "delivered": 145,
        "cancelled": 10
      },
      "average_order_value": 125.50,
      "total_revenue": 40160.00
    },
    "revenue": {
      "total_revenue": 40160.00,
      "current_month_revenue": 28500.00,
      "last_month_revenue": 24200.00,
      "revenue_growth": 17.77,
      "revenue_by_payment_method": {
        "paypal": 18072.00,
        "stripe": 15048.00,
        "bank_transfer": 7040.00
      }
    }
  }
}
```

### Top Performing Products

**Endpoint:** GET `/api/v1/admin/analytics/products/top-performing`

**Parameters:**
- `limit`: Integer (default: 10, max: 50)

**Sample Response:**
```json
{
  "success": true,
  "message": "Top performing products retrieved successfully",
  "data": [
    {
      "id": 1,
      "name": "Premium Wireless Headphones",
      "sku": "PWH-001",
      "price": 199.99,
      "total_sold": 85,
      "total_revenue": 16999.15
    },
    {
      "id": 2,
      "name": "Smart Watch Pro",
      "sku": "SWP-001",
      "price": 299.99,
      "total_sold": 42,
      "total_revenue": 12599.58
    }
  ]
}
```

## Enhanced User Management API

### Create User (Admin)

**Endpoint:** POST `/api/v1/admin/users`

**Sample Request:**
```json
{
  "username": "john_merchant",
  "email": "john@merchant.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Smith",
  "phone": "+1234567890",
  "role": "merchant",
  "timezone": "America/New_York",
  "language": "en",
  "country": "United States",
  "city": "New York"
}
```

### Update User Status

**Endpoint:** PUT `/api/v1/admin/users/{user_id}/status`

**Sample Request:**
```json
{
  "action": "verify_email",
  "reason": "Email verification completed by admin"
}
```

**Available Actions:**
- `activate` - Activate user account
- `deactivate` - Deactivate user account
- `suspend` - Suspend user account
- `verify_email` - Mark email as verified
- `verify_phone` - Mark phone as verified
- `lock_account` - Lock account for security
- `unlock_account` - Unlock account
- `reset_password` - Generate password reset token

### User Activity History

**Endpoint:** GET `/api/v1/admin/users/{user_id}/activities`

**Parameters:**
- `limit`: Integer (default: 50, max: 200)

**Sample Response:**
```json
{
  "success": true,
  "message": "User activities retrieved successfully",
  "data": [
    {
      "id": 123,
      "activity_type": "login",
      "description": "User logged in successfully",
      "ip_address": "192.168.1.100",
      "created_at": "2023-06-15T14:30:22"
    },
    {
      "id": 122,
      "activity_type": "profile_updated",
      "description": "Profile updated by user",
      "ip_address": "192.168.1.100",
      "created_at": "2023-06-15T12:15:10"
    }
  ]
}
```

## Notification System

### Send Notification

**Endpoint:** POST `/api/v1/admin/notifications/send`

**Sample Request:**
```json
{
  "user_id": 123,
  "type": "email",
  "title": "Order Confirmation",
  "message": "Your order #12345 has been confirmed and is being processed.",
  "category": "order",
  "action_url": "/orders/12345",
  "priority": 2
}
```

### Bulk Notification

**Endpoint:** POST `/api/v1/admin/notifications/bulk`

**Sample Request:**
```json
{
  "user_ids": [123, 124, 125],
  "type": "push",
  "title": "New Product Launch",
  "message": "Check out our latest product - Smart Watch Pro!",
  "category": "marketing",
  "action_url": "/products/smart-watch-pro"
}
```
