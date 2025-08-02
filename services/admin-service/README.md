# Payment Gateway Admin Service - Enhanced E-commerce Platform

## Overview

This is a comprehensive admin service for a payment gateway microservices system that has been enhanced with full e-commerce functionality. The service provides administrative capabilities for managing users, products, orders, payments, analytics, and notifications.

## Features

### ✅ User Management
- **Registration & Authentication**: JWT-based authentication with role-based access control
- **Profile Management**: Complete user profile management with preferences
- **User Roles**: Admin, User, Merchant, Support roles with different permissions
- **Account Security**: Failed login tracking, account locking, password reset
- **User Activity Tracking**: Comprehensive logging of user activities
- **Session Management**: Multi-device session tracking and management

### ✅ Product Catalog
- **Product Management**: Full CRUD operations for products
- **Categories**: Hierarchical category system with nested categories
- **Inventory Tracking**: Real-time inventory management with low stock alerts
- **Product Images**: Image upload and gallery management
- **Product Status**: Active, Inactive, Out of Stock, Discontinued states
- **SEO Support**: Meta titles, descriptions, and URL slugs
- **Pricing**: Support for regular price, compare price, and cost price

### ✅ Shopping Cart (Models Ready)
- **Cart Persistence**: Both user and guest cart support
- **Cart Items**: Product quantity and pricing management
- **Session-based Carts**: For non-registered users
- **Cart Expiration**: Automatic cleanup of abandoned carts

### ✅ Order Processing (Models Ready)
- **Order Management**: Complete order lifecycle management
- **Order Status Tracking**: Pending, Confirmed, Processing, Shipped, Delivered, Cancelled
- **Payment Status**: Separate payment status tracking
- **Customer Information**: Billing and shipping address management
- **Order Items**: Product snapshots at time of purchase
- **Guest Orders**: Support for non-registered customer orders

### ✅ Payment Integration (Models Ready)
- **Multiple Gateways**: Support for PayPal, Stripe, bank transfers
- **Transaction Management**: Payment tracking and reconciliation
- **Payment Status**: Real-time payment status updates
- **Gateway Responses**: Store gateway transaction details
- **Refund Support**: Payment refund tracking

### ✅ Search & Recommendations (Service Layer)
- **Product Search**: Full-text search across products
- **Advanced Filtering**: Price, category, status, stock filtering
- **Sorting**: Multiple sorting options
- **Pagination**: Efficient pagination for large datasets

### ✅ Notifications
- **Multi-channel Notifications**: Email, SMS, Push, In-app
- **Notification Templates**: Reusable templates with variables
- **User Preferences**: Per-user notification preferences by category
- **Bulk Notifications**: Send to multiple users or system-wide
- **Notification History**: Track delivery status and read receipts
- **Template Management**: Create and manage notification templates

### ✅ Analytics
- **Comprehensive Dashboard**: Real-time analytics and metrics
- **User Analytics**: Registration trends, activity patterns, user segmentation
- **Product Analytics**: Sales performance, inventory levels, category distribution
- **Order Analytics**: Order trends, revenue tracking, payment method analysis
- **Revenue Analytics**: Revenue growth, payment method breakdown
- **Traffic Analytics**: User activity tracking and engagement metrics
- **Customer Insights**: Lifetime value, repeat customer analysis
- **Export Capabilities**: JSON, CSV, Excel export formats

## Technical Architecture

### Backend Stack
- **FastAPI**: Modern, fast web framework for building APIs
- **SQLAlchemy**: SQL toolkit and ORM
- **PostgreSQL**: Primary database
- **Redis**: Caching and session storage
- **Pydantic**: Data validation using Python type annotations
- **Alembic**: Database migration tool

### Authentication & Security
- **JWT Tokens**: Secure token-based authentication
- **Password Hashing**: Bcrypt for secure password storage
- **Role-based Access**: Admin, User, Merchant, Support roles
- **Rate Limiting**: API rate limiting middleware
- **Input Validation**: Comprehensive input validation with Pydantic

### Database Models

#### User Management
- `User`: Core user information and authentication
- `UserSession`: Active user sessions tracking
- `UserActivity`: User activity logging
- `UserNotificationPreference`: Notification preferences per user

#### Product Management
- `Product`: Product information, pricing, inventory
- `ProductCategory`: Hierarchical category system

#### E-commerce
- `Cart`: Shopping cart for users and guests
- `CartItem`: Individual items in shopping carts
- `Order`: Order information and status
- `OrderItem`: Individual items in orders
- `Payment`: Payment transactions and status

#### System
- `AdminConfig`: System configuration settings
- `SystemSettings`: Key-value configuration store
- `Notification`: Notification messages and delivery status
- `NotificationTemplate`: Reusable notification templates

## API Endpoints

### User Management (`/api/v1/admin/users`)
- `POST /` - Create new user (Admin)
- `GET /` - List users with filtering and pagination
- `GET /{user_id}` - Get user details
- `PUT /{user_id}` - Update user information
- `PUT /{user_id}/status` - Update user status (activate, deactivate, etc.)
- `PUT /{user_id}/role` - Update user role (Super Admin only)
- `POST /login` - User authentication
- `PUT /{user_id}/password` - Change password
- `GET /{user_id}/activities` - Get user activity history
- `GET /{user_id}/sessions` - Get active user sessions
- `PUT /{user_id}/notification-preferences` - Update notification preferences
- `GET /statistics/overview` - User statistics for dashboard

### Product Management (`/api/v1/admin/products`)
- `POST /` - Create new product
- `GET /` - List products with filtering and search
- `GET /{product_id}` - Get product details
- `PUT /{product_id}` - Update product information
- `DELETE /{product_id}` - Delete product (soft delete)
- `PUT /{product_id}/inventory` - Update inventory
- `POST /{product_id}/images` - Upload product images
- `POST /categories` - Create product category
- `GET /categories` - List categories
- `GET /categories/{category_id}` - Get category details
- `PUT /categories/{category_id}` - Update category
- `DELETE /categories/{category_id}` - Delete category
- `GET /statistics/overview` - Product statistics

### Analytics (`/api/v1/admin/analytics`)
- `GET /dashboard` - Comprehensive dashboard analytics
- `GET /products/top-performing` - Top selling products
- `GET /customers/insights` - Customer behavior insights
- `GET /revenue/summary` - Revenue analytics
- `GET /users/summary` - User analytics
- `GET /products/summary` - Product analytics
- `GET /traffic/summary` - Traffic analytics
- `GET /export` - Export analytics data

### Dashboard (`/api/v1/admin/dashboard`)
- `GET /stats` - Dashboard statistics
- `GET /metrics` - Platform metrics
- `GET /alerts` - System alerts

### Settings (`/api/v1/admin/settings`)
- `GET /` - List all settings
- `POST /` - Create new setting
- `PUT /{setting_key}` - Update setting
- `DELETE /{setting_key}` - Delete setting

## Installation & Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd payment-gateway-microservices/services/admin-service
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Set up database**
   ```bash
   # Make sure PostgreSQL is running and create the database
   createdb admin_service
   
   # Run database setup
   python setup_db.py
   ```

6. **Run the application**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
   ```

   The service will be available at:
   - API: http://localhost:8001
   - Documentation: http://localhost:8001/docs
   - Health Check: http://localhost:8001/health

## Environment Variables

```env
# Database
DATABASE_URL=postgresql://username:password@localhost:5432/admin_service

# Redis
REDIS_URL=redis://localhost:6379

# JWT Configuration
JWT_SECRET=your-super-secret-jwt-key-change-in-production
JWT_ALGORITHM=HS256

# Service Configuration
SERVICE_NAME=admin-service
SERVICE_PORT=8000
DEBUG=false

# Admin Configuration
SUPER_ADMIN_EMAIL=admin@paymentgateway.com
ADMIN_SESSION_TIMEOUT=3600

# External Service URLs
USER_SERVICE_URL=http://localhost:8001
TRANSACTION_SERVICE_URL=http://localhost:8002
PAYMENT_SERVICE_URL=http://localhost:8003
EXCHANGE_RATE_SERVICE_URL=http://localhost:8004
NOTIFICATION_SERVICE_URL=http://localhost:8005
```

## Docker Setup

1. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

2. **Access the application**
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health

## API Documentation

Once the application is running, you can access:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## Authentication

All endpoints (except health check and root) require authentication via Bearer Token:

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/admin/users
```

## Testing

Run tests with:
```bash
pytest
```

## Development

### Adding New Features

1. **Models**: Add new database models in `app/models/`
2. **Schemas**: Add Pydantic schemas in `app/schemas/`
3. **Services**: Add business logic in `app/services/`
4. **APIs**: Add endpoints in `app/api/v1/`
5. **Update**: Register new routes in `app/main.py`

### Database Migrations

```bash
# Generate migration
alembic revision --autogenerate -m "Add new table"

# Apply migration
alembic upgrade head
```

## Production Considerations

1. **Security**
   - Change default JWT secret
   - Use strong database passwords
   - Enable HTTPS
   - Implement proper rate limiting

2. **Performance**
   - Use Redis for caching
   - Implement database connection pooling
   - Add database indexes for frequently queried fields

3. **Monitoring**
   - Set up application logging
   - Monitor database performance
   - Track API response times

4. **Backup**
   - Regular database backups
   - File storage backups (for uploaded images)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License.
