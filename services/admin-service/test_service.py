#!/usr/bin/env python3
"""
Simple test script to verify the admin service is working correctly.
"""

import asyncio
import httpx
import sys

async def test_endpoints():
    """Test key endpoints to verify the service is working."""
    base_url = "http://localhost:8001"
    
    async with httpx.AsyncClient() as client:
        try:
            # Test health endpoint
            print("Testing health endpoint...")
            health_response = await client.get(f"{base_url}/health")
            if health_response.status_code == 200:
                print("✅ Health endpoint OK")
                print(f"   Response: {health_response.json()}")
            else:
                print("❌ Health endpoint failed")
                return False
            
            # Test root endpoint
            print("\nTesting root endpoint...")
            root_response = await client.get(f"{base_url}/")
            if root_response.status_code == 200:
                print("✅ Root endpoint OK")
                print(f"   Response: {root_response.json()}")
            else:
                print("❌ Root endpoint failed")
                return False
            
            # Test docs endpoint (should return HTML)
            print("\nTesting docs endpoint...")
            docs_response = await client.get(f"{base_url}/docs")
            if docs_response.status_code == 200:
                print("✅ API documentation OK")
            else:
                print("❌ API documentation failed")
                return False
            
            print("\n🎉 All basic tests passed! The admin service is running correctly.")
            return True
            
        except Exception as e:
            print(f"❌ Error connecting to service: {e}")
            print("Make sure the service is running on http://localhost:8001")
            return False

if __name__ == "__main__":
    result = asyncio.run(test_endpoints())
    sys.exit(0 if result else 1)
