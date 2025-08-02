#!/bin/bash

# Payment Gateway Microservices Startup Script
echo "🚀 Starting Payment Gateway Microservices..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before running again."
    exit 1
fi

# Build and start all services
echo "🔨 Building and starting all services..."
docker-compose up -d --build

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 30

# Check service health
echo "🏥 Checking service health..."
services=("gateway:8000" "user-service:8001" "payment-service:8002" "transaction-service:8003" "notification-service:8004" "audit-service:8005" "exchange-rate-service:8006" "admin-service:8007")

for service in "${services[@]}"; do
    name=$(echo $service | cut -d: -f1)
    port=$(echo $service | cut -d: -f2)
    
    if curl -s http://localhost:$port/health > /dev/null; then
        echo "✅ $name is healthy"
    else
        echo "❌ $name is not responding"
    fi
done

# Check nginx
if curl -s http://localhost/health > /dev/null; then
    echo "✅ nginx load balancer is healthy"
else
    echo "❌ nginx load balancer is not responding"
fi

echo ""
echo "🎉 Payment Gateway Microservices are running!"
echo ""
echo "📖 API Documentation:"
echo "   Main Gateway: http://localhost/api/gateway/docs"
echo "   Aggregated:   http://localhost:8000/docs/aggregated"
echo ""
echo "🔗 Service URLs:"
echo "   Gateway:      http://localhost:8000"
echo "   User:         http://localhost:8001"
echo "   Payment:      http://localhost:8002"
echo "   Transaction:  http://localhost:8003"
echo "   Notification: http://localhost:8004"
echo "   Audit:        http://localhost:8005"
echo "   Exchange:     http://localhost:8006"
echo "   Admin:        http://localhost:8007"
echo ""
echo "🌐 nginx Routes:"
echo "   Users:        http://localhost/api/users/"
echo "   Payments:     http://localhost/api/payments/"
echo "   Transactions: http://localhost/api/transactions/"
echo "   Notifications: http://localhost/api/notifications/"
echo "   Audit:        http://localhost/api/audit/"
echo "   Rates:        http://localhost/api/rates/"
echo "   Admin:        http://localhost/api/admin/"
echo ""
echo "📊 Monitoring:"
echo "   Health Check: http://localhost/health"
echo "   Circuit Breaker: http://localhost:8000/circuit-breaker/status"
echo ""
echo "🛑 To stop all services: docker-compose down"
echo "📋 To view logs: docker-compose logs -f"