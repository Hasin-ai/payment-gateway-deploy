# Notification Service 📧

A robust and scalable microservice for handling multi-channel notifications including email, SMS, push notifications, and webhooks.

## Features ✨

- **Multi-Channel Support**: Email, SMS, Push notifications, and Webhooks
- **Template Management**: Dynamic template rendering with Jinja2
- **User Preferences**: Granular notification preferences per user
- **Queue Processing**: Asynchronous notification processing with retry logic
- **Bulk Notifications**: Send notifications to multiple users efficiently
- **Database Integration**: PostgreSQL with SQLAlchemy ORM
- **Redis Support**: For caching and enhanced queue management
- **Health Monitoring**: Built-in health checks and monitoring
- **RESTful API**: Complete REST API with OpenAPI documentation

## Architecture 🏗️

This notification service is built with a clean, modular, and event-driven architecture:

- **API Layer (FastAPI)**: High-performance async API for receiving notification requests
- **Queue System**: Asynchronous processing with PostgreSQL-based queues
- **Channel Strategy**: Pluggable channel implementations for different notification types
- **Template Engine**: Jinja2-powered template rendering with caching
- **User Preferences**: Fine-grained control over notification settings
- **Background Processing**: Dedicated workers for notification delivery
- **Monitoring**: Health checks and comprehensive logging

## Quick Start 🚀

### Using Docker Compose (Recommended)

1. **Clone and navigate to the service:**
   ```bash
   cd notification-service
   ```

2. **Start all services (including database and Redis):**
   ```bash
   docker-compose -f docker-compose.dev.yml up -d
   ```

3. **Check service health:**
   ```bash
   curl http://localhost:8004/health
   ```

4. **View API documentation:**
   ```
   http://localhost:8004/docs
   ```

### Manual Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start the service:**
   ```bash
   ./start.sh
   ```

## API Endpoints 🔌

### Core Notification Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/notifications/send` | Send notification to user |
| `POST` | `/api/v1/notifications/bulk` | Send bulk notifications |
| `GET` | `/api/v1/notifications/{id}/status` | Get notification status |
| `GET` | `/api/v1/notifications/user/{user_id}/history` | Get user notification history |
| `POST` | `/api/v1/notifications/{id}/retry` | Retry failed notification |
| `DELETE` | `/api/v1/notifications/{id}` | Cancel queued notification |
| `GET` | `/api/v1/notifications/stats` | Get delivery statistics |

### Template Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/templates` | List all templates |
| `POST` | `/api/v1/templates` | Create new template |
| `GET` | `/api/v1/templates/{key}` | Get specific template |
| `PUT` | `/api/v1/templates/{key}` | Update template |
| `DELETE` | `/api/v1/templates/{key}` | Delete template |
| `POST` | `/api/v1/templates/render` | Render template with data |

### User Preferences

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/preferences/{user_id}` | Get user preferences |
| `PUT` | `/api/v1/preferences/{user_id}` | Update user preferences |
| `POST` | `/api/v1/preferences/{user_id}/contact` | Update contact info |
| `GET` | `/api/v1/preferences/{user_id}/channels` | Get available channels |

## Usage Examples 📋

### Send Single Notification

```bash
curl -X POST "http://localhost:8004/api/v1/notifications/send" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-service-token" \
  -d '{
    "user_id": 123,
    "notification_type": "TRANSACTION_CREATED",
    "channels": ["email", "sms"],
    "template_key": "transaction_created_email",
    "template_data": {
      "user_name": "John Doe",
      "transaction_id": "TXN-12345",
      "amount": "$100.00",
      "recipient_email": "jane@example.com"
    },
    "priority": "HIGH"
  }'
```

### Send Bulk Notifications

```bash
curl -X POST "http://localhost:8004/api/v1/notifications/bulk" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-service-token" \
  -d '{
    "user_ids": [123, 456, 789],
    "notification_type": "MARKETING",
    "channels": ["email"],
    "template_key": "monthly_newsletter",
    "template_data": {
      "month": "January",
      "offers": ["50% off premium", "Free trial extension"]
    }
  }'
```

### Create Template

```bash
curl -X POST "http://localhost:8004/api/v1/templates" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-service-token" \
  -d '{
    "template_key": "welcome_email",
    "template_name": "Welcome Email",
    "description": "Welcome email for new users",
    "channel": "email",
    "subject_template": "Welcome to {{ service_name }}!",
    "body_template": "<h1>Hello {{ user_name }}!</h1><p>Welcome to our service.</p>",
    "required_variables": ["user_name", "service_name"],
    "category": "onboarding"
  }'
```

## Configuration ⚙️

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://admin:admin123@localhost:5432/payment_gateway

# Redis (optional)
REDIS_URL=redis://localhost:6379

# Service
SERVICE_NAME=notification-service
SERVICE_PORT=8004
DEBUG=false

# Email (SMTP)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_USE_TLS=true
EMAIL_FROM_NAME=Payment Gateway
EMAIL_FROM_ADDRESS=noreply@paymentgateway.com

# SMS (Twilio)
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
SMS_FROM_NUMBER=+1234567890

# Push Notifications (Firebase)
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-credentials.json
FIREBASE_PROJECT_ID=your-firebase-project

# JWT for inter-service auth
JWT_SECRET=your-super-secret-jwt-key
JWT_ALGORITHM=HS256
```

### config.yaml

```yaml
server:
  port: 8004
  host: "0.0.0.0"

channels:
  email:
    enabled: true
  sms:
    enabled: true
  push:
    enabled: true
  webhook:
    enabled: true

retry:
  attempts: 3
  backoff_factor: 2

templates:
  path: "app/templates"
  cache_duration: 3600

logging:
  level: INFO
  format: json
```

## Notification Channels 📱

### Email
- **SMTP Support**: Gmail, SendGrid, AWS SES, custom SMTP
- **HTML Templates**: Rich HTML email templates with CSS
- **Attachments**: Support for file attachments
- **Validation**: Email format validation

### SMS
- **Providers**: Twilio, Nexmo/Vonage
- **International**: Support for international numbers
- **Validation**: Phone number format validation
- **Fallback**: Mock SMS for development

### Push Notifications
- **Firebase**: Firebase Cloud Messaging (FCM)
- **Platforms**: iOS, Android, Web
- **Targeting**: Device tokens and topics
- **Fallback**: Mock push for development

### Webhook
- **HTTP/HTTPS**: POST requests to external URLs
- **Retry Logic**: Configurable retry attempts
- **Security**: Signature verification support
- **Timeout**: Configurable request timeouts

## Template System 📝

### Template Variables

Templates support Jinja2 syntax with automatic escaping:

```html
<!-- Email Template -->
<h1>Hello {{ user_name }}!</h1>
<p>Your transaction {{ transaction_id }} for {{ amount }} has been {{ status }}.</p>

{% if urgent %}
<div class="alert">This requires immediate attention!</div>
{% endif %}
```

### Required vs Optional Variables

- **Required Variables**: Must be provided or template rendering fails
- **Optional Variables**: Can be omitted, will render as empty
- **Validation**: Pre-render validation for missing required variables

## User Preferences 👤

Users can control:

- **Channel Preferences**: Enable/disable email, SMS, push per user
- **Notification Types**: Control which types of notifications to receive
- **Contact Information**: Email addresses, phone numbers, device tokens
- **Frequency**: Daily digest, immediate, or disabled
- **Language**: Template language preferences

## Queue Processing ⚡

- **Asynchronous**: Non-blocking notification processing
- **Priority Levels**: LOW, NORMAL, HIGH, URGENT
- **Retry Logic**: Exponential backoff for failed notifications
- **Status Tracking**: Complete audit trail of notification attempts
- **Batch Processing**: Efficient bulk notification handling

## Monitoring & Health 📊

### Health Checks

```bash
# Service health
GET /health

# Database connectivity
GET /health/db

# External services
GET /health/external
```

### Metrics

- **Delivery Rates**: Success/failure rates per channel
- **Processing Times**: Average notification processing time
- **Queue Depth**: Current queue size and processing rate
- **Error Rates**: Failed notification percentages

## Security 🔒

- **JWT Authentication**: Service-to-service authentication
- **Input Validation**: Comprehensive request validation
- **SQL Injection**: Protected with SQLAlchemy ORM
- **Rate Limiting**: Configurable rate limits per endpoint
- **Data Privacy**: Secure handling of user contact information

## Development 🔧

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/test_notifications.py
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Run migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Adding New Channels

1. Create channel class in `app/channels/`
2. Implement `BaseChannel` interface
3. Add to `channel_map` in `__init__.py`
4. Update configuration
5. Add tests

## Production Deployment 🚀

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8004
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004"]
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notification-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: notification-service
  template:
    metadata:
      labels:
        app: notification-service
    spec:
      containers:
      - name: notification-service
        image: notification-service:latest
        ports:
        - containerPort: 8004
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
```

### Performance Tuning

- **Database**: Connection pooling, read replicas
- **Redis**: Cluster mode for high availability
- **Workers**: Multiple worker processes for CPU-bound tasks
- **Caching**: Template caching, user preference caching
- **Load Balancing**: Multiple service instances

## Troubleshooting 🔍

### Common Issues

1. **Database Connection**: Check DATABASE_URL and PostgreSQL status
2. **Email Delivery**: Verify SMTP credentials and settings
3. **SMS Sending**: Check Twilio/provider credentials
4. **Queue Processing**: Monitor background worker status
5. **Template Rendering**: Validate template syntax and variables

### Debugging

```bash
# Enable debug logging
export DEBUG=true

# Check service logs
docker-compose logs notification-service

# Database connection test
docker-compose exec notification-service python -c "from app.core.database import engine; print(engine.execute('SELECT 1').fetchone())"
```

## Contributing 🤝

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Make changes and add tests
4. Run tests: `pytest`
5. Submit pull request

## License 📄

This project is licensed under the MIT License - see the LICENSE file for details.

## Support 💬

For questions and support:
- Create an issue on GitHub
- Check the API documentation at `/docs`
- Review the health endpoint at `/health`
````