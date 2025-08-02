import httpx
import sys

API_BASE = "http://localhost:8000/api/v1/admin"
ADMIN_EMAIL = "admin@paymentgateway.com"
ADMIN_PASSWORD = "admin123"  # Change if you know the actual password

def login(email, password):
    resp = httpx.post(f"{API_BASE}/users/login", json={"email": email, "password": password})
    if resp.status_code == 200 and "access_token" in resp.json():
        return resp.json()["access_token"]
    print("Login failed:", resp.text)
    sys.exit(1)

def test_endpoint(token, endpoint, method="get", data=None):
    headers = {"Authorization": f"Bearer {token}"}
    url = f"{API_BASE}/{endpoint}"
    resp = getattr(httpx, method)(url, headers=headers, json=data)
    print(f"Testing {method.upper()} {url}")
    print("Status:", resp.status_code)
    print("Response:", resp.text)
    print("---")

def main():
    token = login(ADMIN_EMAIL, ADMIN_PASSWORD)
    # Test endpoints
    test_endpoint(token, "dashboard/stats")
    test_endpoint(token, "dashboard/metrics")
    test_endpoint(token, "users")
    # Add more endpoints as needed

if __name__ == "__main__":
    main()
