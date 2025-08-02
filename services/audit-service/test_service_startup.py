#!/usr/bin/env python3
"""
Test script to verify the audit service can start without rate limiting
"""

import sys
import os
import asyncio
from contextlib import asynccontextmanager

# Add the app directory to Python path
sys.path.append(os.path.dirname(__file__))

async def test_service_startup():
    """Test that the service can start without rate limiting"""
    try:
        print("🔍 Testing service imports...")
        
        # Test core imports
        from app.core.config import settings
        from app.core.database import get_db
        from app.main import app
        
        print("✓ Core modules imported successfully")
        
        # Test that rate limiting is removed
        print("🔍 Checking middleware configuration...")
        
        # Check that RateLimitMiddleware is not in the app
        middleware_classes = [type(middleware).__name__ for middleware in app.user_middleware]
        print(f"Active middleware: {middleware_classes}")
        
        if "RateLimitMiddleware" in middleware_classes:
            print("❌ Rate limiting middleware still present!")
            return False
        else:
            print("✓ Rate limiting middleware successfully removed")
        
        # Test that rate limiting config is removed
        print("🔍 Checking configuration...")
        
        config_attrs = dir(settings)
        rate_limit_attrs = [attr for attr in config_attrs if 'RATE_LIMIT' in attr]
        
        if rate_limit_attrs:
            print(f"❌ Rate limiting configuration still present: {rate_limit_attrs}")
            return False
        else:
            print("✓ Rate limiting configuration successfully removed")
        
        # Test API routes
        print("🔍 Testing API routes...")
        
        from app.api.v1 import audit, analytics
        print("✓ API routes imported successfully")
        
        # Test schemas and services
        print("🔍 Testing schemas and services...")
        
        from app.schemas.audit import AuditEventCreate
        from app.services.audit_service import AuditService
        from app.services.analytics_service import AnalyticsService
        
        print("✓ Schemas and services imported successfully")
        
        print("\n🎉 All tests passed! Service is ready to run without rate limiting.")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

async def test_health_endpoint():
    """Test that we can create a test client and call the health endpoint"""
    try:
        print("🔍 Testing health endpoint...")
        
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/health")
        
        if response.status_code == 200:
            print("✓ Health endpoint responds successfully")
            print(f"Response: {response.json()}")
            return True
        else:
            print(f"❌ Health endpoint failed with status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Health endpoint test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("=== Audit Service Test Suite ===\n")
    
    startup_ok = await test_service_startup()
    health_ok = await test_health_endpoint()
    
    print("\n=== Test Results ===")
    print(f"Service startup: {'✓ PASS' if startup_ok else '❌ FAIL'}")
    print(f"Health endpoint: {'✓ PASS' if health_ok else '❌ FAIL'}")
    
    if startup_ok and health_ok:
        print("\n🎉 All tests passed! The service is ready to run.")
        print("\nTo start the service:")
        print("  python start_service.py")
        print("  # OR")
        print("  python -m uvicorn app.main:app --host 0.0.0.0 --port 8000")
        return True
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)