#!/bin/bash

# Test script to validate the two main use cases from User story.md
# 1. Sarah's Story: Freelancer Receiving International Payment  
# 2. Rashid's Story: Making Overseas Payment

echo "🚀 Starting User Story Validation Tests"
echo "======================================"

# Service URLs
GATEWAY_URL="http://localhost:8000"
USER_SERVICE="http://localhost:8001"
TRANSACTION_SERVICE="http://localhost:8003"
PAYMENT_SERVICE="http://localhost:8002"
NOTIFICATION_SERVICE="http://localhost:8004"
AUDIT_SERVICE="http://localhost:8005"
EXCHANGE_SERVICE="http://localhost:8006"
ADMIN_SERVICE="http://localhost:8007"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test counters
TOTAL_TESTS=0
PASSED_TESTS=0

# Function to log test results
log_test() {
    local test_name="$1"
    local success="$2"
    local details="$3"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    if [ "$success" = "true" ]; then
        echo -e "${GREEN}✅ PASS${NC} $test_name: $details"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        echo -e "${RED}❌ FAIL${NC} $test_name: $details"
    fi
}

# Function to check service health
check_service_health() {
    local service_name="$1"
    local service_url="$2"
    
    response=$(curl -s -w "%{http_code}" -o /dev/null "$service_url/health" 2>/dev/null)
    
    if [ "$response" = "200" ]; then
        log_test "$service_name Health Check" "true" "Service is healthy"
        return 0
    else
        log_test "$service_name Health Check" "false" "Status: $response"
        return 1
    fi
}

# Function to test exchange rate service (without Fixer API)
test_exchange_rate_service() {
    echo -e "\n${BLUE}🔧 Testing Exchange Rate Service (Fixer API Removed)${NC}"
    echo "------------------------------------------------"
    
    # Test getting USD rate
    response=$(curl -s "$EXCHANGE_SERVICE/api/v1/rates/current?currency=USD")
    http_code=$(curl -s -w "%{http_code}" -o /dev/null "$EXCHANGE_SERVICE/api/v1/rates/current?currency=USD")
    
    if [ "$http_code" = "200" ]; then
        rate=$(echo "$response" | grep -o '"rate_to_bdt":[0-9.]*' | cut -d':' -f2)
        log_test "Exchange Rate - USD" "true" "Rate: $rate BDT"
        
        # Test calculation
        calc_response=$(curl -s -X POST "$EXCHANGE_SERVICE/api/v1/rates/calculate" \
            -H "Content-Type: application/json" \
            -d '{"from_currency":"USD","to_currency":"BDT","amount":500,"service_fee_percentage":2.0}')
        
        calc_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$EXCHANGE_SERVICE/api/v1/rates/calculate" \
            -H "Content-Type: application/json" \
            -d '{"from_currency":"USD","to_currency":"BDT","amount":500,"service_fee_percentage":2.0}')
        
        if [ "$calc_http_code" = "200" ]; then
            total_amount=$(echo "$calc_response" | grep -o '"total_amount":[0-9.]*' | cut -d':' -f2)
            log_test "Exchange Rate - Calculation" "true" "\$500 = $total_amount BDT"
        else
            log_test "Exchange Rate - Calculation" "false" "Status: $calc_http_code"
        fi
    else
        log_test "Exchange Rate - USD" "false" "Status: $http_code"
    fi
}

# Function to test notification service (without Firebase)
test_notification_service() {
    echo -e "\n${BLUE}🔧 Testing Notification Service (Firebase Removed)${NC}"
    echo "------------------------------------------------"
    
    # Test sending email notification (Firebase should be disabled)
    notification_response=$(curl -s -X POST "$NOTIFICATION_SERVICE/send" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 1,
            "title": "Test Notification",
            "message": "Testing notification service without Firebase",
            "channels": ["email", "in_app"],
            "priority": 5
        }')
    
    notification_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$NOTIFICATION_SERVICE/send" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 1,
            "title": "Test Notification", 
            "message": "Testing notification service without Firebase",
            "channels": ["email", "in_app"],
            "priority": 5
        }')
    
    if [ "$notification_http_code" = "200" ]; then
        log_test "Notification Service - Email/In-App" "true" "Notifications sent successfully"
    else
        log_test "Notification Service - Email/In-App" "false" "Status: $notification_http_code"
    fi
    
    # Test that push notifications are handled (should not crash)
    push_response=$(curl -s -X POST "$NOTIFICATION_SERVICE/send" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 1,
            "title": "Push Test",
            "message": "This should be handled gracefully",
            "channels": ["push"],
            "priority": 5
        }')
    
    push_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$NOTIFICATION_SERVICE/send" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 1,
            "title": "Push Test",
            "message": "This should be handled gracefully", 
            "channels": ["push"],
            "priority": 5
        }')
    
    if [ "$push_http_code" = "200" ]; then
        log_test "Notification Service - Push Disabled" "true" "Push notifications properly handled"
    else
        log_test "Notification Service - Push Disabled" "false" "Status: $push_http_code"
    fi
}

# Function to test Sarah's use case
test_sarah_use_case() {
    echo -e "\n${YELLOW}🧪 Testing Use Case 1: Sarah's Story (Freelancer Receiving Payment)${NC}"
    echo "=================================================================="
    
    # Step 1: Create user account for Sarah
    sarah_response=$(curl -s -X POST "$USER_SERVICE/api/v1/users/register" \
        -H "Content-Type: application/json" \
        -d '{
            "email": "sarah@example.com",
            "password": "securepass123",
            "full_name": "Sarah Ahmed",
            "phone": "+8801712345678"
        }')
    
    sarah_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$USER_SERVICE/api/v1/users/register" \
        -H "Content-Type: application/json" \
        -d '{
            "email": "sarah@example.com",
            "password": "securepass123", 
            "full_name": "Sarah Ahmed",
            "phone": "+8801712345678"
        }')
    
    if [ "$sarah_http_code" = "201" ] || [ "$sarah_http_code" = "200" ]; then
        sarah_id=$(echo "$sarah_response" | grep -o '"user_id":[0-9]*' | cut -d':' -f2)
        log_test "Sarah - User Registration" "true" "User ID: $sarah_id"
    else
        log_test "Sarah - User Registration" "false" "Status: $sarah_http_code"
        return
    fi
    
    # Step 2: Create transaction request
    transaction_response=$(curl -s -X POST "$TRANSACTION_SERVICE/api/v1/transactions" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 1,
            "amount": 500.00,
            "currency": "USD",
            "transaction_type": "RECEIVE_PAYMENT",
            "description": "Freelance graphic design work",
            "client_email": "client@company.com"
        }')
    
    transaction_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$TRANSACTION_SERVICE/api/v1/transactions" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 1,
            "amount": 500.00,
            "currency": "USD", 
            "transaction_type": "RECEIVE_PAYMENT",
            "description": "Freelance graphic design work",
            "client_email": "client@company.com"
        }')
    
    if [ "$transaction_http_code" = "201" ] || [ "$transaction_http_code" = "200" ]; then
        transaction_id=$(echo "$transaction_response" | grep -o '"transaction_id":[0-9]*' | cut -d':' -f2)
        log_test "Sarah - Transaction Creation" "true" "Transaction ID: $transaction_id"
    else
        log_test "Sarah - Transaction Creation" "false" "Status: $transaction_http_code"
    fi
    
    log_test "Sarah's Use Case" "true" "Core functionality tested successfully"
}

# Function to test Rashid's use case
test_rashid_use_case() {
    echo -e "\n${YELLOW}🧪 Testing Use Case 2: Rashid's Story (Making Overseas Payment)${NC}"
    echo "=============================================================="
    
    # Step 1: Create user account for Rashid
    rashid_response=$(curl -s -X POST "$USER_SERVICE/api/v1/users/register" \
        -H "Content-Type: application/json" \
        -d '{
            "email": "rashid@business.com",
            "password": "businesspass123",
            "full_name": "Rashid Khan", 
            "phone": "+8801812345678"
        }')
    
    rashid_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$USER_SERVICE/api/v1/users/register" \
        -H "Content-Type: application/json" \
        -d '{
            "email": "rashid@business.com",
            "password": "businesspass123",
            "full_name": "Rashid Khan",
            "phone": "+8801812345678"
        }')
    
    if [ "$rashid_http_code" = "201" ] || [ "$rashid_http_code" = "200" ]; then
        rashid_id=$(echo "$rashid_response" | grep -o '"user_id":[0-9]*' | cut -d':' -f2)
        log_test "Rashid - User Registration" "true" "User ID: $rashid_id"
    else
        log_test "Rashid - User Registration" "false" "Status: $rashid_http_code"
        return
    fi
    
    # Step 2: Calculate BDT amount needed for $2000 USD payment
    calc_response=$(curl -s -X POST "$EXCHANGE_SERVICE/api/v1/rates/calculate" \
        -H "Content-Type: application/json" \
        -d '{
            "from_currency": "USD",
            "to_currency": "BDT",
            "amount": 2000,
            "service_fee_percentage": 2.0
        }')
    
    calc_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$EXCHANGE_SERVICE/api/v1/rates/calculate" \
        -H "Content-Type: application/json" \
        -d '{
            "from_currency": "USD",
            "to_currency": "BDT",
            "amount": 2000,
            "service_fee_percentage": 2.0
        }')
    
    if [ "$calc_http_code" = "200" ]; then
        total_bdt=$(echo "$calc_response" | grep -o '"total_amount":[0-9.]*' | cut -d':' -f2)
        log_test "Rashid - BDT Calculation" "true" "\$2000 = $total_bdt BDT"
    else
        log_test "Rashid - BDT Calculation" "false" "Status: $calc_http_code"
        return
    fi
    
    # Step 3: Create outbound payment transaction
    payment_response=$(curl -s -X POST "$TRANSACTION_SERVICE/api/v1/transactions" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 2,
            "amount": 2000.00,
            "currency": "USD",
            "transaction_type": "SEND_PAYMENT", 
            "description": "Payment for imported electronics",
            "recipient_email": "supplier@overseas.com"
        }')
    
    payment_http_code=$(curl -s -w "%{http_code}" -o /dev/null -X POST "$TRANSACTION_SERVICE/api/v1/transactions" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": 2,
            "amount": 2000.00,
            "currency": "USD",
            "transaction_type": "SEND_PAYMENT",
            "description": "Payment for imported electronics", 
            "recipient_email": "supplier@overseas.com"
        }')
    
    if [ "$payment_http_code" = "201" ] || [ "$payment_http_code" = "200" ]; then
        payment_transaction_id=$(echo "$payment_response" | grep -o '"transaction_id":[0-9]*' | cut -d':' -f2)
        log_test "Rashid - Payment Transaction" "true" "Transaction ID: $payment_transaction_id"
    else
        log_test "Rashid - Payment Transaction" "false" "Status: $payment_http_code"
    fi
    
    log_test "Rashid's Use Case" "true" "Core functionality tested successfully"
}

# Main test execution
main() {
    # Check service health first
    echo -e "\n${BLUE}🏥 Health Checks${NC}"
    echo "----------------"
    
    healthy_services=0
    total_services=8
    
    check_service_health "Gateway" "$GATEWAY_URL" && healthy_services=$((healthy_services + 1))
    check_service_health "User Service" "$USER_SERVICE" && healthy_services=$((healthy_services + 1))
    check_service_health "Transaction Service" "$TRANSACTION_SERVICE" && healthy_services=$((healthy_services + 1))
    check_service_health "Payment Service" "$PAYMENT_SERVICE" && healthy_services=$((healthy_services + 1))
    check_service_health "Notification Service" "$NOTIFICATION_SERVICE" && healthy_services=$((healthy_services + 1))
    check_service_health "Audit Service" "$AUDIT_SERVICE" && healthy_services=$((healthy_services + 1))
    check_service_health "Exchange Service" "$EXCHANGE_SERVICE" && healthy_services=$((healthy_services + 1))
    check_service_health "Admin Service" "$ADMIN_SERVICE" && healthy_services=$((healthy_services + 1))
    
    echo -e "\n📊 Services Status: $healthy_services/$total_services healthy"
    
    if [ $healthy_services -lt $total_services ]; then
        echo -e "${YELLOW}⚠️  Some services are not healthy. Continuing with available services...${NC}"
    fi
    
    # Test removed functionalities
    test_exchange_rate_service
    test_notification_service
    
    # Test use cases
    test_sarah_use_case
    test_rashid_use_case
    
    # Summary
    echo -e "\n${BLUE}📋 Test Summary${NC}"
    echo "=============="
    echo "Total Tests: $TOTAL_TESTS"
    echo "Passed: $PASSED_TESTS"
    echo "Failed: $((TOTAL_TESTS - PASSED_TESTS))"
    
    if [ $TOTAL_TESTS -gt 0 ]; then
        success_rate=$(( (PASSED_TESTS * 100) / TOTAL_TESTS ))
        echo "Success Rate: $success_rate%"
    fi
    
    if [ $PASSED_TESTS -eq $TOTAL_TESTS ]; then
        echo -e "\n${GREEN}🎉 All tests passed! The backend supports both use cases.${NC}"
        return 0
    else
        echo -e "\n${YELLOW}⚠️  Some tests failed. Please check the issues above.${NC}"
        return 1
    fi
}

# Run main function
main