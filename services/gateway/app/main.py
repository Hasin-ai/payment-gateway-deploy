from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import asyncio
from typing import Dict, Any
import time
import logging
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Circuit breaker configuration
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func, *args, **kwargs):
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
            else:
                raise HTTPException(status_code=503, detail="Service temporarily unavailable")
        
        try:
            result = await func(*args, **kwargs)
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
            
            raise e

# Service URLs
SERVICES = {
    "user-service": "http://user-service:8001",
    "payment-service": "http://payment-service:8002", 
    "transaction-service": "http://transaction-service:8003",
    "notification-service": "http://notification-service:8004",
    "audit-service": "http://audit-service:8005",
    "exchange-rate-service": "http://exchange-rate-service:8006",
    "admin-service": "http://admin-service:8007"
}

# Circuit breakers for each service
circuit_breakers = {service: CircuitBreaker() for service in SERVICES}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Gateway service starting up...")
    yield
    # Shutdown
    logger.info("Gateway service shutting down...")

app = FastAPI(
    title="Payment Gateway API",
    description="Centralized API Gateway with Circuit Breaker Pattern",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Payment Gateway API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Aggregate health check from all services"""
    health_status = {"gateway": "healthy", "services": {}}
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        for service_name, service_url in SERVICES.items():
            try:
                response = await client.get(f"{service_url}/health")
                health_status["services"][service_name] = {
                    "status": "healthy" if response.status_code == 200 else "unhealthy",
                    "response_time": response.elapsed.total_seconds()
                }
            except Exception as e:
                health_status["services"][service_name] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
    
    return health_status

@app.get("/docs/aggregated")
async def get_aggregated_docs():
    """Aggregate OpenAPI specs from all services"""
    aggregated_docs = {
        "openapi": "3.0.0",
        "info": {
            "title": "Payment Gateway - Aggregated API Documentation",
            "version": "1.0.0",
            "description": "Complete API documentation for all microservices"
        },
        "servers": [{"url": "http://localhost", "description": "Main server"}],
        "paths": {},
        "components": {"schemas": {}}
    }
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        for service_name, service_url in SERVICES.items():
            try:
                response = await client.get(f"{service_url}/openapi.json")
                if response.status_code == 200:
                    service_spec = response.json()
                    
                    # Add service paths with prefix
                    if "paths" in service_spec:
                        for path, methods in service_spec["paths"].items():
                            prefixed_path = f"/api/{service_name.replace('-service', 's')}{path}"
                            aggregated_docs["paths"][prefixed_path] = methods
                    
                    # Add service schemas
                    if "components" in service_spec and "schemas" in service_spec["components"]:
                        for schema_name, schema_def in service_spec["components"]["schemas"].items():
                            aggregated_docs["components"]["schemas"][f"{service_name}_{schema_name}"] = schema_def
                            
            except Exception as e:
                logger.error(f"Failed to fetch docs from {service_name}: {e}")
    
    return aggregated_docs

async def proxy_request(service_name: str, path: str, method: str, request: Request):
    """Proxy request to service with circuit breaker"""
    service_url = SERVICES.get(service_name)
    if not service_url:
        raise HTTPException(status_code=404, detail="Service not found")
    
    circuit_breaker = circuit_breakers[service_name]
    
    async def make_request():
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Forward headers
            headers = dict(request.headers)
            headers.pop("host", None)
            
            # Get request body if present
            body = None
            if method.upper() in ["POST", "PUT", "PATCH"]:
                body = await request.body()
            
            # Make the request
            response = await client.request(
                method=method,
                url=f"{service_url}{path}",
                headers=headers,
                content=body,
                params=request.query_params
            )
            
            return response
    
    try:
        response = await circuit_breaker.call(make_request)
        
        # Log the request for audit
        logger.info(f"Proxied {method} {path} to {service_name} - Status: {response.status_code}")
        
        return JSONResponse(
            content=response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
            status_code=response.status_code,
            headers=dict(response.headers)
        )
        
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Service timeout")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Service unavailable")
    except Exception as e:
        logger.error(f"Error proxying to {service_name}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Service-specific routes with circuit breaker
@app.api_route("/api/users/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_user_service(path: str, request: Request):
    return await proxy_request("user-service", f"/{path}", request.method, request)

@app.api_route("/api/payments/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_payment_service(path: str, request: Request):
    return await proxy_request("payment-service", f"/{path}", request.method, request)

@app.api_route("/api/transactions/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_transaction_service(path: str, request: Request):
    return await proxy_request("transaction-service", f"/{path}", request.method, request)

@app.api_route("/api/notifications/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_notification_service(path: str, request: Request):
    return await proxy_request("notification-service", f"/{path}", request.method, request)

@app.api_route("/api/audit/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_audit_service(path: str, request: Request):
    return await proxy_request("audit-service", f"/{path}", request.method, request)

@app.api_route("/api/rates/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_exchange_rate_service(path: str, request: Request):
    return await proxy_request("exchange-rate-service", f"/{path}", request.method, request)

@app.api_route("/api/admin/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_admin_service(path: str, request: Request):
    return await proxy_request("admin-service", f"/{path}", request.method, request)

@app.get("/circuit-breaker/status")
async def get_circuit_breaker_status():
    """Get status of all circuit breakers"""
    status = {}
    for service_name, cb in circuit_breakers.items():
        status[service_name] = {
            "state": cb.state,
            "failure_count": cb.failure_count,
            "last_failure_time": cb.last_failure_time
        }
    return status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)