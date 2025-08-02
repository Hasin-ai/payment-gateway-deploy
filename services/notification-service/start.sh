#!/bin/bash

# Notification Service Startup Script

echo "🚀 Starting Notification Service..."

# Set environment variables if not already set
export SERVICE_NAME=${SERVICE_NAME:-"notification-service"}
export SERVICE_PORT=${SERVICE_PORT:-"8004"}
export DEBUG=${DEBUG:-"false"}

# Check if database URL is set
if [ -z "$DATABASE_URL" ]; then
    echo "⚠️  DATABASE_URL not set, using default..."
    export DATABASE_URL="postgresql://admin:admin123@localhost:5432/payment_gateway"
fi

# Check if Redis URL is set
if [ -z "$REDIS_URL" ]; then
    echo "⚠️  REDIS_URL not set, using default..."
    export REDIS_URL="redis://localhost:6379"
fi

# Install dependencies if not already installed
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

echo "📦 Activating virtual environment..."
source venv/bin/activate

echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Run database migrations (if alembic is configured)
echo "🗄️  Running database migrations..."
# alembic upgrade head

echo "🔧 Starting Notification Service on port $SERVICE_PORT..."

# Start the service
if [ "$DEBUG" = "true" ]; then
    echo "🐛 Starting in debug mode..."
    uvicorn app.main:app --host 0.0.0.0 --port $SERVICE_PORT --reload --log-level debug
else
    echo "🚀 Starting in production mode..."
    uvicorn app.main:app --host 0.0.0.0 --port $SERVICE_PORT --workers 4
fi
