# Payment Gateway Microservices - Project Structure

## 📁 Complete Project Structure

```
payment-gateway-microservices/
├── 📄 README.md                    # Main documentation
├── 📄 User story.md                # User stories and requirements
├── 📄 PROJECT_STRUCTURE.md         # This file
├── 📄 docker-compose.yml           # Main orchestration file
├── 📄 nginx.conf                   # Centralized routing configuration
├── 📄 init-db.sql                  # Database initialization
├── 📄 .env.example                 # Environment variables template
├── 📄 start.sh                     # Startup script
├── 📄 test_api.py                  # API testing script
│
├── 🌐 gateway/                     # Gateway Service (Port 8000)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # Circuit breaker & API aggregation
│
├── 👥 user-service/                # User Service (Port 8001)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   ├── 📄 .env
│   ├── 📄 API_EXAMPLES.md
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # JWT auth, user management
│
├── 💳 payment-service/             # Payment Service (Port 8002)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # PayPal & SSLCommerz integration
│
├── 📊 transaction-service/         # Transaction Service (Port 8003)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # Transaction management & limits
│
├── 📧 notification-service/        # Notification Service (Port 8004)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # Multi-channel notifications
│
├── 🔍 audit-service/               # Audit Service (Port 8005)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   ├── 📄 .env
│   ├── 📄 DATABASE_SETUP.md
│   ├── 📄 RATE_LIMITING_REMOVAL.md
│   ├── 📄 alembic.ini
│   ├── 📄 init_db.py
│   ├── 📄 start_service.py
│   ├── 📄 test_audit_service.py
│   ├── 📄 test_service_startup.py
│   ├── 📁 alembic/                 # Database migrations
│   ├── 📁 __pycache__/
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # Audit logging & compliance
│
├── 💱 exchange-rate-service/       # Exchange Rate Service (Port 8006)
│   ├── 📄 Dockerfile
│   ├── 📄 requirements.txt
│   ├── 📄 .env
│   ├── 📄 API_DOCUMENTATION.md
│   ├── 📁 venv/
│   └── 📁 app/
│       ├── 📄 __init__.py
│       └── 📄 main.py              # Currency conversion & rates
│
└── ⚙️ admin-service/               # Admin Service (Port 8007)
    ├── 📄 Dockerfile
    ├── 📄 requirements.txt
    ├── 📄 .env
    ├── 📄 .env.example
    ├── 📄 README.md
    ├── 📄 FIXED.md
    ├── 📄 api_samples.md
    ├── 📄 docker-compose.yml
    ├── 📄 setup_database.py
    ├── 📄 setup_db.py
    ├── 📄 test_service.py
    ├── 📁 .venv/
    ├── 📁 .vscode/
    └── 📁 app/
        ├── 📄 __init__.py
        └── 📄 main.py              # Admin dashboard & management
```

## 🏗️ Architecture Components

### 🌐 nginx Load Balancer
- **File**: `nginx.conf`
- **Purpose**: Centralized routing, rate limiting, SSL termination
- **Features**:
  - Route-based load balancing
  - Rate limiting zones (API, auth, payment)
  - Security headers
  - Upstream service definitions

### 🐳 Docker Orchestration
- **File**: `docker-compose.yml`
- **Services**: 
  - PostgreSQL database
  - Redis cache
  - nginx load balancer
  - 8 microservices
- **Networks**: Isolated payment-network
- **Volumes**: Persistent data storage

### 🗄️ Database Schema
- **File**: `init-db.sql`
- **Structure**: Schema separation per service
  - `users` schema - User Service
  - `payments` schema - Payment Service
  - `transactions` schema - Transaction Service
  - `notifications` schema - Notification Service
  - `audit` schema - Audit Service
  - `exchange_rates` schema - Exchange Rate Service
  - `admin` schema - Admin Service

## 📋 Service Details

### 1. Gateway Service 🌐
```
gateway/
├── app/main.py          # Circuit breaker implementation
├── requirements.txt     # FastAPI, httpx, pydantic
└── Dockerfile          # Python 3.11 container
```

**Key Features:**
- Circuit breaker pattern for all downstream services
- API documentation aggregation
- Health check aggregation
- Request proxying with failure handling

### 2. User Service 👥
```
user-service/
├── app/main.py          # JWT auth, user CRUD
├── requirements.txt     # FastAPI, SQLAlchemy, passlib, jose
├── .env                 # Service configuration
└── API_EXAMPLES.md      # Usage examples
```

**Database Tables:**
- `users.users` - User accounts
- `users.user_sessions` - Active sessions
- `users.user_roles` - Role assignments

### 3. Payment Service 💳
```
payment-service/
├── app/main.py          # PayPal & SSLCommerz integration
├── requirements.txt     # FastAPI, httpx for API calls
└── Dockerfile          # Container configuration
```

**Database Tables:**
- `payments.payments` - Payment records
- `payments.payment_methods` - User payment methods
- `payments.refunds` - Refund tracking

### 4. Transaction Service 📊
```
transaction-service/
├── app/main.py          # Transaction management & limits
├── requirements.txt     # FastAPI, SQLAlchemy
└── Dockerfile          # Container configuration
```

**Database Tables:**
- `transactions.transactions` - Transaction records
- `transactions.transaction_limits` - User limits
- `transactions.transaction_fees` - Fee configuration

### 5. Notification Service 📧
```
notification-service/
├── app/main.py          # Multi-channel notifications
├── requirements.txt     # FastAPI, SMTP, Twilio, Firebase
└── Dockerfile          # Container configuration
```

**Database Tables:**
- `notifications.notifications` - Notification records
- `notifications.notification_templates` - Message templates
- `notifications.user_notification_preferences` - User preferences

### 6. Audit Service 🔍
```
audit-service/
├── app/main.py          # Audit logging & compliance
├── alembic/             # Database migrations
├── init_db.py          # Database initialization
├── test_audit_service.py # Comprehensive tests
└── DATABASE_SETUP.md    # Setup documentation
```

**Database Tables:**
- `audit.audit_logs` - Comprehensive audit trail
- `audit.audit_queue` - Async processing queue

### 7. Exchange Rate Service 💱
```
exchange-rate-service/
├── app/main.py          # Currency conversion
├── API_DOCUMENTATION.md # Complete API docs
└── .env                # API keys configuration
```

**Database Tables:**
- `exchange_rates.rates` - Current and historical rates
- `exchange_rates.rate_providers` - Provider configuration

### 8. Admin Service ⚙️
```
admin-service/
├── app/main.py          # Admin dashboard
├── README.md           # Comprehensive documentation
├── setup_database.py   # Database setup
└── test_service.py     # Service tests
```

**Database Tables:**
- `admin.admin_config` - System configuration
- `admin.system_settings` - Key-value settings

## 🔧 Development Tools

### 🚀 Startup Script
- **File**: `start.sh`
- **Purpose**: One-command startup with health checks
- **Features**:
  - Docker validation
  - Environment file creation
  - Service health verification
  - URL display for easy access

### 🧪 API Testing
- **File**: `test_api.py`
- **Purpose**: Comprehensive API testing
- **Coverage**:
  - All service health checks
  - User registration and authentication
  - Payment flow testing
  - Transaction creation
  - Notification sending
  - Exchange rate calculations

### 📝 Configuration
- **File**: `.env.example`
- **Purpose**: Environment variables template
- **Includes**:
  - Database connections
  - API keys for external services
  - SMTP/SMS/Push notification settings
  - Security configurations

## 🔒 Security Implementation

### Authentication Flow
1. User registers via User Service
2. JWT token generated with expiration
3. Session tracked in database
4. Token validated on each request
5. Audit log created for all actions

### Data Protection
- Sensitive data masked in audit logs
- Password hashing with bcrypt
- JWT tokens with configurable expiration
- Database schema separation
- Rate limiting at nginx level

### Compliance Features
- GDPR data retention policies
- PCI DSS payment data handling
- Comprehensive audit trails
- Data masking for sensitive information

## 🚀 Deployment Strategy

### Development
```bash
./start.sh                    # Local development
python test_api.py           # API testing
docker-compose logs -f       # Monitor logs
```

### Production
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Scaling
```bash
docker-compose up -d --scale user-service=3 --scale payment-service=2
```

## 📊 Monitoring & Observability

### Health Checks
- Individual service health endpoints
- Aggregated health via gateway
- Circuit breaker status monitoring
- Database connectivity checks

### Logging
- Structured JSON logging
- Centralized audit logging
- Service-specific log levels
- Request/response tracking

### Metrics
- Transaction volume and success rates
- Payment processing metrics
- User activity analytics
- System performance metrics

## 🎯 Key Implementation Highlights

1. **Centralized Routing**: nginx handles all routing, rate limiting, and load balancing
2. **Minimal Gateway**: Gateway focuses only on circuit breaking and API aggregation
3. **Schema Separation**: Each service has its own database schema
4. **Comprehensive Audit**: All actions logged with data masking
5. **Multi-Channel Notifications**: Email, SMS, Push, In-app support
6. **Real-time Exchange Rates**: Multiple provider integration with fallback
7. **Transaction Limits**: Configurable daily/monthly/yearly limits
8. **Payment Integration**: Full PayPal and SSLCommerz support
9. **Circuit Breaker**: Resilience pattern for service failures
10. **Complete Testing**: Automated API testing for all services

This architecture provides a production-ready, scalable payment gateway system that can handle the complete user journey from registration to international payments with full audit trails and compliance features.