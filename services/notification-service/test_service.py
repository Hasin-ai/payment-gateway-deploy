#!/usr/bin/env python3
"""
Test script for the Notification Service
"""

import asyncio
import httpx
import json
from datetime import datetime

BASE_URL = "http://localhost:8004"

async def test_health():
    """Test health endpoint"""
    print("🔍 Testing health endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/health")
            print(f"✅ Health check: {response.status_code}")
            print(f"   Response: {response.json()}")
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Health check failed: {e}")
            return False

async def test_root():
    """Test root endpoint"""
    print("\n🔍 Testing root endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/")
            print(f"✅ Root endpoint: {response.status_code}")
            data = response.json()
            print(f"   Service: {data.get('service')}")
            print(f"   Features: {len(data.get('features', []))} features")
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Root endpoint failed: {e}")
            return False

async def test_docs():
    """Test documentation endpoint"""
    print("\n🔍 Testing docs endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/docs")
            print(f"✅ Docs endpoint: {response.status_code}")
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Docs endpoint failed: {e}")
            return False

async def test_legacy_notification():
    """Test legacy notification endpoint (without auth)"""
    print("\n🔍 Testing legacy notification endpoint...")
    
    test_notification = {
        "recipient": "test@example.com",
        "channel": "email",
        "templateId": "welcome_email",
        "data": {
            "user_name": "Test User",
            "service_name": "Payment Gateway"
        }
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{BASE_URL}/api/v1/notifications",
                json=test_notification,
                timeout=10.0
            )
            print(f"✅ Legacy notification: {response.status_code}")
            if response.status_code in [200, 202]:
                data = response.json()
                print(f"   Job ID: {data.get('job_id')}")
                print(f"   Status: {data.get('status')}")
            else:
                print(f"   Response: {response.text}")
            return response.status_code in [200, 202]
        except Exception as e:
            print(f"❌ Legacy notification failed: {e}")
            return False

async def run_tests():
    """Run all tests"""
    print("🚀 Starting Notification Service Tests\n")
    
    tests = [
        ("Health Check", test_health),
        ("Root Endpoint", test_root),
        ("Documentation", test_docs),
        ("Legacy Notification", test_legacy_notification),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    print("\n" + "="*50)
    print("📊 TEST RESULTS")
    print("="*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n📈 Summary: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The notification service is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the service configuration and logs.")
    
    return passed == total

if __name__ == "__main__":
    asyncio.run(run_tests())
