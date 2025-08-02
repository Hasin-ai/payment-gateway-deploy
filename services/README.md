# Payment Gateway Microservices - Complete Implementation

A comprehensive, production-ready payment gateway system built with microservices architecture using FastAPI. This system handles international payments between Bangladesh and global markets with full PayPal and SSLCommerz integration.

## 🏗️ Architecture Overview

This system consists of 8 specialized microservices with centralized nginx routing and minimal gateway responsibilities:

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│     nginx       │────│   Gateway        │────│   Services      │
│  Load Balancer  │    │ Circuit Breaker  │    │   (8 Services)  │
│  Rate Limiting  │    │ API Aggregation  │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 🚀 Services Overview

### 1. **Gateway Service** 🌐 (Port: 8000)
**Minimal Responsibilities:**
- API documentation aggregation from all services
- Circuit breaker pattern implementation  
- Basic request/response transformation
- Health check aggregation

**Removed from Gateway (Now in nginx):**
- Rate limiting → nginx
- Load balancing → nginx  
- Authentication middleware → nginx
- Request routing → nginx

### 2. **User Service** 👥 (Port: 8001)
**Core Features:**
- User registration with email verification
- JWT token generation and validation
- Password reset functionality
- Profile management (update, delete)
- Session management
- Role-based access control (RBAC)

**Database Schema:**
- Users: id, email, password_hash, first_name, last_name, phone, status, created_at, updated_at
- UserSessions: id, user_id, token, expires_at, created_at
- UserRoles: id, user_id, role, permissions

### 3. **Payment Service** � (Port: 8002)
**Integration Requirements:**
- PayPal REST API integration
- SSLCommerz payment gateway integration
- Webhook endpoints for payment status updates
- Payment method management
- Refund processing capabilities

**Key Endpoints:**
- `POST /initiate` - Initialize payment
- `POST /confirm` - Confirm payment
- `POST /refund` - Process refund
- `GET /status/{transaction_id}` - Get payment status
- `POST /webhook/paypal` - PayPal webhook
- `POST /webhook/sslcommerz` - SSLCommerz IPN

### 4. **Transaction Service** 📊 (Port: 8003)
**Features:**
- Transaction creation and lifecycle management
- Payment limits enforcement
- Transaction history with pagination
- Fee calculation engine
- Transaction analytics and reporting
- Multi-currency transaction support

**Database Schema:**
- Transactions: id, user_id, amount, currency, status, payment_method, fees, created_at
- TransactionLimits: id, user_id, daily_limit, monthly_limit, transaction_limit
- TransactionFees: id, transaction_type, percentage, fixed_amount, currency

### 5. **Notification Service** 📧 (Port: 8004)
**Multi-Channel Support:**
- Email notifications (SMTP integration)
- SMS notifications (Twilio integration)
- Push notifications (Firebase integration)
- Template management system
- Notification preferences per user
- Delivery status tracking

**Template Categories:**
- Registration confirmation
- Password reset
- Payment confirmation
- Transaction alerts
- System notifications

### 6. **Audit Service** 🔍 (Port: 8005)
**Comprehensive Logging:**
- All API requests/responses logging
- User action tracking
- Payment transaction auditing
- Data masking for sensitive information (PII, payment details)
- Compliance reporting (GDPR, PCI-DSS)
- Real-time monitoring dashboards

**Data Retention:**
- Transaction logs: 7 years
- User activity logs: 2 years
- System logs: 1 year
- Error logs: 6 months

### 7. **Exchange Rate Service** 💱 (Port: 8006)
**Rate Management:**
- Integration with multiple rate providers (Fixer.io, CurrencyAPI, etc.)
- Real-time rate fetching with fallback providers
- Rate caching with configurable TTL
- Historical rate storage and retrieval
- Currency conversion calculations
- Rate change notifications

**Supported Currencies:**
- Primary: USD, EUR, GBP, BDT
- Extended: CAD, AUD, JPY, CHF, etc.

### 8. **Admin Service** ⚙️ (Port: 8007)
**Dashboard Features:**
- User management (view, suspend, activate)
- Transaction monitoring and management
- System configuration management
- Analytics dashboards
- Health monitoring of all services
- Audit log viewer with search and filters

## 🛠️ Technology Stack

### Backend Framework
- **FastAPI**: Modern, fast web framework for building APIs
- **Python 3.11+**: Programming language
- **Pydantic**: Data validation and settings management
- **SQLAlchemy**: Database ORM with schema separation
- **Alembic**: Database migrations

### Database & Caching
- **PostgreSQL**: Primary database with schema separation per service
- **Redis**: Caching and session storage

### Infrastructure
- **Docker**: Containerization for all services
- **Docker Compose**: Multi-container orchestration
- **nginx**: Centralized reverse proxy, load balancing, and rate limiting

### Security
- **JWT**: Authentication tokens with session management
- **bcrypt**: Password hashing
- **Rate limiting**: Centralized in nginx (removed from individual services)
- **Data masking**: Sensitive information protection in audit logs

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+
- Git

### 1. Clone and Setup
```bash
git clone <repository-url>
cd payment-gateway-microservices

# Copy environment file
cp .env.example .env
```

### 2. Configure Environment Variables
Edit `.env` with your specific configuration:
```env
# Database
DATABASE_URL=postgresql://postgres:postgres123@postgres:5432/payment_gateway

# Redis
REDIS_URL=redis://redis:6379

# JWT
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production

# Payment Providers
PAYPAL_CLIENT_ID=your-paypal-client-id
PAYPAL_CLIENT_SECRET=your-paypal-client-secret
SSLCOMMERZ_STORE_ID=your-sslcommerz-store-id
SSLCOMMERZ_STORE_PASSWORD=your-sslcommerz-password

# Notification Services
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token

# Exchange Rate APIs
EXCHANGE_RATE_API_KEY=your-exchange-rate-api-key
```

### 3. Start All Services
```bash
# Start all services with Docker Compose
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Verify Installation
```bash
# Check nginx (main entry point)
curl http://localhost/health

# Check individual services
curl http://localhost:8000/health  # Gateway
curl http://localhost:8001/health  # User Service
curl http://localhost:8002/health  # Payment Service
# ... etc
```

## 📖 API Documentation

### Centralized Access via nginx:
- **Main Gateway**: http://localhost/api/gateway/docs
- **User Management**: http://localhost/api/users/docs
- **Payments**: http://localhost/api/payments/docs
- **Transactions**: http://localhost/api/transactions/docs
- **Notifications**: http://localhost/api/notifications/docs
- **Audit Logs**: http://localhost/api/audit/docs
- **Exchange Rates**: http://localhost/api/rates/docs
- **Admin Panel**: http://localhost/api/admin/docs

### Direct Service Access:
- **Gateway**: http://localhost:8000/docs
- **User Service**: http://localhost:8001/docs
- **Payment Service**: http://localhost:8002/docs
- **Transaction Service**: http://localhost:8003/docs
- **Notification Service**: http://localhost:8004/docs
- **Audit Service**: http://localhost:8005/docs
- **Exchange Rate Service**: http://localhost:8006/docs
- **Admin Service**: http://localhost:8007/docs

### Aggregated Documentation:
- **Complete API Docs**: http://localhost:8000/docs/aggregated

## 🔧 Development

### Running Individual Services
```bash
# Navigate to service directory
cd user-service

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the service
uvicorn app.main:app --reload --port 8001
```

### Database Management
```bash
# Initialize databases (first time)
docker-compose exec postgres psql -U postgres -f /docker-entrypoint-initdb.d/init-db.sql

# Run migrations for audit service
docker-compose exec audit-service python init_db.py

# Check database status
docker-compose exec postgres psql -U postgres -d payment_gateway -c "\dt"
```

### Testing Services
```bash
# Test user registration
curl -X POST http://localhost/api/users/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123","first_name":"Test","last_name":"User"}'

# Test user login
curl -X POST http://localhost/api/users/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# Test exchange rate
curl http://localhost/api/rates/current?currency=USD

# Test payment initiation
curl -X POST http://localhost/api/payments/initiate \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"amount":100,"currency":"USD","payment_method":"paypal"}'
```

## 🔒 Security Features

### Centralized Security (nginx)
- **Rate Limiting**: 100 requests/minute for API, 20/minute for auth, 10/minute for payments
- **SSL Termination**: HTTPS support with security headers
- **IP-based Protection**: Configurable IP whitelisting/blacklisting

### Application Security
- **JWT Authentication**: Secure token-based authentication with session tracking
- **Password Security**: bcrypt hashing with salt
- **Data Masking**: Sensitive data automatically masked in audit logs
- **RBAC**: Role-based access control with granular permissions

### Compliance Features
- **Audit Logging**: Comprehensive audit trail for all actions
- **Data Retention**: Configurable retention policies
- **PCI DSS**: Payment data handling compliance
- **GDPR**: Data protection and privacy compliance

## 🏗️ Deployment

### Production Deployment
```bash
# Build all services
docker-compose build

# Deploy with production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Scale services as needed
docker-compose up -d --scale user-service=3 --scale payment-service=2
```

### Environment-Specific Configuration
```bash
# Development
docker-compose up -d

# Staging
docker-compose -f docker-compose.yml -f docker-compose.staging.yml up -d

# Production
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## 📊 Monitoring & Analytics

### Health Monitoring
```bash
# Check all services health
curl http://localhost/health

# Check circuit breaker status
curl http://localhost:8000/circuit-breaker/status

# Check notification stats
curl http://localhost/api/notifications/stats

# Check transaction analytics
curl http://localhost/api/transactions/analytics/summary
```

### Logging
- **Centralized Logging**: All services log to stdout/stderr
- **Structured Logs**: JSON format for easy parsing
- **Log Levels**: Configurable per service
- **Audit Trail**: Complete audit logging in audit service

## 🎯 User Journey Implementation

### Sarah's Freelancer Story (Receiving Payment)
1. **Registration**: `POST /api/users/register`
2. **PayPal Setup**: Store PayPal email in user profile
3. **Payment Request**: `POST /api/transactions/create`
4. **Client Payment**: `POST /api/payments/initiate` (SSLCommerz)
5. **Payment Validation**: Webhook processing
6. **PayPal Payout**: Automatic payout via PayPal API
7. **Notifications**: Email notifications throughout process

### Rashid's Business Story (Sending Payment)
1. **Login**: `POST /api/users/login`
2. **Payment Setup**: `POST /api/transactions/create` for international payment
3. **Limits Check**: Automatic limit verification
4. **BDT Collection**: `POST /api/payments/initiate` (SSLCommerz)
5. **USD Payout**: Automatic PayPal payout to supplier
6. **Confirmation**: Complete transaction tracking

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes following the architecture principles
4. Add tests for new functionality
5. Update documentation
6. Submit a pull request

### Development Guidelines
- Follow FastAPI best practices
- Maintain service independence
- Use proper error handling
- Add comprehensive logging
- Write meaningful tests

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the API documentation
- Review the user stories for implementation examples

## 🏆 Key Features Implemented

- ✅ Complete 8-service microservice architecture
- ✅ Centralized nginx routing with rate limiting
- ✅ PayPal and SSLCommerz payment integration
- ✅ Multi-currency support with real-time exchange rates
- ✅ Comprehensive audit logging with data masking
- ✅ Multi-channel notification system
- ✅ Transaction limits and fee management
- ✅ Circuit breaker pattern for resilience
- ✅ JWT authentication with session management
- ✅ Docker containerization for all services
- ✅ Database schema separation per service
- ✅ Complete API documentation
- ✅ Production-ready configuration

---

**Ready for Production Deployment** 🚀


