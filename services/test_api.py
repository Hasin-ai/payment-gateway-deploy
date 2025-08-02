#!/usr/bin/env python3
"""
Payment Gateway Microservices API Testing Script
Tests all services and their key endpoints
"""

import requests
import json
import time
from typing import Dict, Any

BASE_URL = "http://localhost:8080"
GATEWAY_URL = "http://localhost:8000"

class APITester:
    def __init__(self):
        self.session = requests.Session()
        self.auth_token = None
        self.user_id = None
        
    def test_service_health(self):
        """Test health endpoints for all services"""
        print("🏥 Testing Service Health...")
        
        services = {
            "nginx": f"{BASE_URL}/health",
            "gateway": f"{GATEWAY_URL}/health",
            "user-service": "http://localhost:8001/health",
            "payment-service": "http://localhost:8002/health", 
            "transaction-service": "http://localhost:8003/health",
            "notification-service": "http://localhost:8004/health",
            "audit-service": "http://localhost:8005/health",
            "exchange-rate-service": "http://localhost:8006/health",
            "admin-service": "http://localhost:8007/health"
        }
        
        for service, url in services.items():
            try:
                response = self.session.get(url, timeout=5)
                if response.status_code == 200:
                    print(f"✅ {service}: Healthy")
                else:
                    print(f"❌ {service}: Unhealthy (Status: {response.status_code})")
            except Exception as e:
                print(f"❌ {service}: Connection failed - {e}")
    
    def test_user_service(self):
        """Test user registration and authentication"""
        print("\n👥 Testing User Service...")
        
        # Test user registration
        user_data = {
            "email": "test@example.com",
            "password": "password123",
            "first_name": "Test",
            "last_name": "User",
            "phone": "+1234567890"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/users/register", json=user_data)
            if response.status_code == 200:
                print("✅ User registration: Success")
                try:
                    result = response.json()
                    self.user_id = result["id"]
                except:
                    print(f"   Response: {response.text}")
            else:
                print(f"⚠️  User registration: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"❌ User registration failed: {e}")
        
        # Test user login
        login_data = {
            "email": "test@example.com",
            "password": "password123"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/users/login", json=login_data)
            if response.status_code == 200:
                print("✅ User login: Success")
                try:
                    result = response.json()
                    self.auth_token = result["access_token"]
                    self.session.headers.update({"Authorization": f"Bearer {self.auth_token}"})
                except:
                    print(f"   Response: {response.text}")
            else:
                print(f"❌ User login: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"❌ User login failed: {e}")
    
    def test_exchange_rate_service(self):
        """Test exchange rate service"""
        print("\n💱 Testing Exchange Rate Service...")
        
        # Test current rate
        try:
            response = self.session.get(f"{BASE_URL}/api/rates/current?currency=USD")
            if response.status_code == 200:
                print("✅ Get current rate: Success")
                rate_data = response.json()
                print(f"   USD to BDT rate: {rate_data.get('data', {}).get('rate_to_bdt', 'N/A')}")
            else:
                print(f"❌ Get current rate: {response.status_code}")
        except Exception as e:
            print(f"❌ Get current rate failed: {e}")
        
        # Test rate calculation
        calc_data = {
            "from_currency": "USD",
            "to_currency": "BDT",
            "amount": 100,
            "service_fee_percentage": 2.0
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/rates/calculate", json=calc_data)
            if response.status_code == 200:
                print("✅ Rate calculation: Success")
                calc_result = response.json()
                print(f"   $100 USD = {calc_result.get('data', {}).get('total_amount', 'N/A')} BDT (with fees)")
            else:
                print(f"❌ Rate calculation: {response.status_code}")
        except Exception as e:
            print(f"❌ Rate calculation failed: {e}")
    
    def test_transaction_service(self):
        """Test transaction service"""
        print("\n📊 Testing Transaction Service...")
        
        if not self.user_id:
            print("⚠️  Skipping transaction tests - no user ID")
            return
        
        # Test transaction creation
        transaction_data = {
            "user_id": self.user_id,
            "amount": 100.00,
            "currency": "USD",
            "transaction_type": "send",
            "recipient_email": "recipient@example.com",
            "description": "Test payment"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/transactions/create", json=transaction_data)
            if response.status_code == 200:
                print("✅ Transaction creation: Success")
                transaction = response.json()
                print(f"   Transaction ID: {transaction.get('transaction_id')}")
                print(f"   Fees: ${transaction.get('fees')}")
            else:
                print(f"❌ Transaction creation: {response.status_code}")
        except Exception as e:
            print(f"❌ Transaction creation failed: {e}")
        
        # Test user limits
        try:
            response = self.session.get(f"{BASE_URL}/api/transactions/limits/{self.user_id}")
            if response.status_code == 200:
                print("✅ Get user limits: Success")
                limits = response.json()
                if limits:
                    limit = limits[0]
                    print(f"   Daily limit: ${limit.get('daily_limit')} (Used: ${limit.get('daily_used')})")
            else:
                print(f"❌ Get user limits: {response.status_code}")
        except Exception as e:
            print(f"❌ Get user limits failed: {e}")
    
    def test_payment_service(self):
        """Test payment service"""
        print("\n💳 Testing Payment Service...")
        
        if not self.user_id:
            print("⚠️  Skipping payment tests - no user ID")
            return
        
        # Test payment initiation
        payment_data = {
            "user_id": self.user_id,
            "amount": 50.00,
            "currency": "USD",
            "payment_method": "paypal",
            "return_url": "http://localhost/success",
            "cancel_url": "http://localhost/cancel"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/payments/initiate", json=payment_data)
            if response.status_code == 200:
                print("✅ Payment initiation: Success")
                payment = response.json()
                print(f"   Transaction ID: {payment.get('transaction_id')}")
                print(f"   Status: {payment.get('status')}")
            else:
                print(f"❌ Payment initiation: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"❌ Payment initiation failed: {e}")
    
    def test_notification_service(self):
        """Test notification service"""
        print("\n📧 Testing Notification Service...")
        
        if not self.user_id:
            print("⚠️  Skipping notification tests - no user ID")
            return
        
        # Test sending notification
        notification_data = {
            "user_id": self.user_id,
            "title": "Test Notification",
            "message": "This is a test notification from the API tester",
            "channels": ["email", "in_app"],
            "priority": 5
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/notifications/send", json=notification_data)
            if response.status_code == 200:
                print("✅ Send notification: Success")
                result = response.json()
                print(f"   Notification IDs: {result.get('notification_ids')}")
            else:
                print(f"❌ Send notification: {response.status_code}")
        except Exception as e:
            print(f"❌ Send notification failed: {e}")
        
        # Test notification stats
        try:
            response = self.session.get(f"{BASE_URL}/api/notifications/stats")
            if response.status_code == 200:
                print("✅ Get notification stats: Success")
                stats = response.json()
                print(f"   Total notifications (30 days): {stats.get('total_notifications', 0)}")
            else:
                print(f"❌ Get notification stats: {response.status_code}")
        except Exception as e:
            print(f"❌ Get notification stats failed: {e}")
    
    def test_audit_service(self):
        """Test audit service"""
        print("\n🔍 Testing Audit Service...")
        
        # Test audit log creation
        audit_data = {
            "user_id": self.user_id,
            "action": "API_TEST",
            "service_name": "test-script",
            "details": {"test": "API testing script"}
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/api/audit/log", json=audit_data)
            if response.status_code == 200:
                print("✅ Create audit log: Success")
            else:
                print(f"❌ Create audit log: {response.status_code}")
        except Exception as e:
            print(f"❌ Create audit log failed: {e}")
    
    def test_gateway_features(self):
        """Test gateway-specific features"""
        print("\n🌐 Testing Gateway Features...")
        
        # Test circuit breaker status
        try:
            response = self.session.get(f"{GATEWAY_URL}/circuit-breaker/status")
            if response.status_code == 200:
                print("✅ Circuit breaker status: Success")
                status = response.json()
                for service, info in status.items():
                    print(f"   {service}: {info.get('state', 'UNKNOWN')}")
            else:
                print(f"❌ Circuit breaker status: {response.status_code}")
        except Exception as e:
            print(f"❌ Circuit breaker status failed: {e}")
        
        # Test aggregated docs
        try:
            response = self.session.get(f"{GATEWAY_URL}/docs/aggregated")
            if response.status_code == 200:
                print("✅ Aggregated documentation: Success")
                docs = response.json()
                print(f"   Total API paths: {len(docs.get('paths', {}))}")
            else:
                print(f"❌ Aggregated documentation: {response.status_code}")
        except Exception as e:
            print(f"❌ Aggregated documentation failed: {e}")
    
    def run_all_tests(self):
        """Run all API tests"""
        print("🧪 Starting Payment Gateway API Tests...\n")
        
        self.test_service_health()
        self.test_user_service()
        self.test_exchange_rate_service()
        self.test_transaction_service()
        self.test_payment_service()
        self.test_notification_service()
        self.test_audit_service()
        self.test_gateway_features()
        
        print("\n✅ API Testing Complete!")
        print("\n📊 Summary:")
        print("   - All core services tested")
        print("   - User registration and authentication")
        print("   - Exchange rate calculations")
        print("   - Transaction creation and limits")
        print("   - Payment initiation")
        print("   - Notification sending")
        print("   - Audit logging")
        print("   - Gateway circuit breaker")

if __name__ == "__main__":
    tester = APITester()
    tester.run_all_tests()