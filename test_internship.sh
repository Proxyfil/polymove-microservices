#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Service URLs
POLYTECH_URL="http://localhost:8080"
ERASMUMU_URL="http://localhost:8081"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Testing PolyMove Microservices${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Function to print test results
print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓ PASS${NC}: $2"
    else
        echo -e "${RED}✗ FAIL${NC}: $2"
    fi
}

# Function to make HTTP request and check status
check_status() {
    local url=$1
    local expected_status=$2
    local response=$(curl -s -w "\n%{http_code}" "$url")
    local body=$(echo "$response" | head -n -1)
    local status=$(echo "$response" | tail -n 1)
    
    if [ "$status" -eq "$expected_status" ]; then
        return 0
    else
        return 1
    fi
}

echo -e "${YELLOW}Step 1: Health Checks${NC}"
echo "----------------------------------------"

# Check Polytech health
curl -s "$POLYTECH_URL/health" > /dev/null 2>&1
print_result $? "Polytech service is healthy"

# Check Erasmumu health
curl -s "$ERASMUMU_URL/health" > /dev/null 2>&1
print_result $? "Erasmumu service is healthy"

echo ""
echo -e "${YELLOW}Step 2: Create Test Data${NC}"
echo "----------------------------------------"

# Create a student with Computer Science domain
echo "Creating student (John Doe - Computer Science)..."
STUDENT_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/student" \
    -H "Content-Type: application/json" \
    -d '{
        "name": "Doe",
        "firstname": "John",
        "domain": "Computer Science"
    }')

STUDENT_ID=$(echo $STUDENT_RESPONSE | grep -o '"student_id":[0-9]*' | grep -o '[0-9]*')
if [ -n "$STUDENT_ID" ]; then
    print_result 0 "Student created with ID: $STUDENT_ID"
else
    print_result 1 "Failed to create student"
    exit 1
fi

# Create another student with Business domain
echo "Creating student (Jane Smith - Business)..."
STUDENT2_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/student" \
    -H "Content-Type: application/json" \
    -d '{
        "name": "Smith",
        "firstname": "Jane",
        "domain": "Business"
    }')

STUDENT2_ID=$(echo $STUDENT2_RESPONSE | grep -o '"student_id":[0-9]*' | grep -o '[0-9]*')
if [ -n "$STUDENT2_ID" ]; then
    print_result 0 "Student created with ID: $STUDENT2_ID"
else
    print_result 1 "Failed to create student"
fi

# Create an offer with Computer Science domain
echo "Creating offer (Software Developer - Computer Science)..."
OFFER_RESPONSE=$(curl -s -X POST "$ERASMUMU_URL/offer" \
    -H "Content-Type: application/json" \
    -d '{
        "title": "Software Developer Intern",
        "link": "https://example.com/job1",
        "city": "Paris",
        "domain": "Computer Science",
        "salary": 1200.00,
        "startDate": "2026-06-01T00:00:00Z",
        "endDate": "2026-08-31T00:00:00Z",
        "available": true
    }')

OFFER_ID=$(echo $OFFER_RESPONSE | grep -o '"id":"[^"]*"' | head -1 | grep -o '[^"]*"$' | tr -d '"')
if [ -n "$OFFER_ID" ]; then
    print_result 0 "Offer created with ID: $OFFER_ID"
else
    print_result 1 "Failed to create offer"
    exit 1
fi

# Create another offer with Engineering domain
echo "Creating offer (Mechanical Engineer - Engineering)..."
OFFER2_RESPONSE=$(curl -s -X POST "$ERASMUMU_URL/offer" \
    -H "Content-Type: application/json" \
    -d '{
        "title": "Mechanical Engineer Intern",
        "link": "https://example.com/job2",
        "city": "Lyon",
        "domain": "Engineering",
        "salary": 1000.00,
        "startDate": "2026-07-01T00:00:00Z",
        "endDate": "2026-09-30T00:00:00Z",
        "available": true
    }')

OFFER2_ID=$(echo $OFFER2_RESPONSE | grep -o '"id":"[^"]*"' | head -1 | grep -o '[^"]*"$' | tr -d '"')
if [ -n "$OFFER2_ID" ]; then
    print_result 0 "Offer created with ID: $OFFER2_ID"
else
    print_result 1 "Failed to create offer"
fi

echo ""
echo -e "${YELLOW}Step 3: Test Internship Registration - Matching Domain${NC}"
echo "----------------------------------------"

# Register student with matching domain (should be approved)
echo "Registering Student $STUDENT_ID for Offer $OFFER_ID (both Computer Science)..."
REGISTRATION_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/internship" \
    -H "Content-Type: application/json" \
    -d "{
        \"student_id\": $STUDENT_ID,
        \"offer_id\": \"$OFFER_ID\"
    }")

echo "$REGISTRATION_RESPONSE" | jq '.' 2>/dev/null || echo "$REGISTRATION_RESPONSE"

STATUS=$(echo $REGISTRATION_RESPONSE | grep -o '"status":"[^"]*"' | grep -o '[^"]*"$' | tr -d '"')
INTERNSHIP_ID=$(echo $REGISTRATION_RESPONSE | grep -o '"id":[0-9]*' | head -1 | grep -o '[0-9]*')

if [ "$STATUS" = "approved" ]; then
    print_result 0 "Registration approved (matching domain)"
else
    print_result 1 "Registration should be approved but got: $STATUS"
fi

echo ""
echo -e "${YELLOW}Step 4: Test Internship Registration - Non-Matching Domain${NC}"
echo "----------------------------------------"

# Register student with non-matching domain (should be rejected)
echo "Registering Student $STUDENT_ID for Offer $OFFER2_ID (Computer Science vs Engineering)..."
REGISTRATION2_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/internship" \
    -H "Content-Type: application/json" \
    -d "{
        \"student_id\": $STUDENT_ID,
        \"offer_id\": \"$OFFER2_ID\"
    }")

echo "$REGISTRATION2_RESPONSE" | jq '.' 2>/dev/null || echo "$REGISTRATION2_RESPONSE"

STATUS2=$(echo $REGISTRATION2_RESPONSE | grep -o '"status":"[^"]*"' | grep -o '[^"]*"$' | tr -d '"')
INTERNSHIP2_ID=$(echo $REGISTRATION2_RESPONSE | grep -o '"id":[0-9]*' | head -1 | grep -o '[0-9]*')

if [ "$STATUS2" = "rejected" ]; then
    print_result 0 "Registration rejected (non-matching domain)"
else
    print_result 1 "Registration should be rejected but got: $STATUS2"
fi

echo ""
echo -e "${YELLOW}Step 5: Test GET Internship Status${NC}"
echo "----------------------------------------"

# Get internship status
if [ -n "$INTERNSHIP_ID" ]; then
    echo "Retrieving internship registration $INTERNSHIP_ID..."
    GET_RESPONSE=$(curl -s "$POLYTECH_URL/internship/$INTERNSHIP_ID")
    echo "$GET_RESPONSE" | jq '.' 2>/dev/null || echo "$GET_RESPONSE"
    
    GET_STATUS=$(echo $GET_RESPONSE | grep -o '"status":"[^"]*"' | grep -o '[^"]*"$' | tr -d '"')
    if [ "$GET_STATUS" = "approved" ]; then
        print_result 0 "Retrieved internship status correctly"
    else
        print_result 1 "Failed to retrieve correct status"
    fi
fi

echo ""
echo -e "${YELLOW}Step 6: Test Edge Cases${NC}"
echo "----------------------------------------"

# Test with non-existent student
echo "Testing with non-existent student (ID: 99999)..."
ERROR_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$POLYTECH_URL/internship" \
    -H "Content-Type: application/json" \
    -d "{
        \"student_id\": 99999,
        \"offer_id\": \"$OFFER_ID\"
    }")

ERROR_STATUS=$(echo "$ERROR_RESPONSE" | tail -n 1)
if [ "$ERROR_STATUS" = "404" ]; then
    print_result 0 "Correctly returned 404 for non-existent student"
else
    print_result 1 "Should return 404 for non-existent student, got: $ERROR_STATUS"
fi

# Test with non-existent offer
echo "Testing with non-existent offer..."
ERROR_RESPONSE2=$(curl -s -w "\n%{http_code}" -X POST "$POLYTECH_URL/internship" \
    -H "Content-Type: application/json" \
    -d "{
        \"student_id\": $STUDENT_ID,
        \"offer_id\": \"507f1f77bcf86cd799439011\"
    }")

ERROR_STATUS2=$(echo "$ERROR_RESPONSE2" | tail -n 1)
if [ "$ERROR_STATUS2" = "404" ]; then
    print_result 0 "Correctly returned 404 for non-existent offer"
else
    print_result 1 "Should return 404 for non-existent offer, got: $ERROR_STATUS2"
fi

# Test GET with non-existent internship ID
echo "Testing GET with non-existent internship ID..."
ERROR_RESPONSE3=$(curl -s -w "\n%{http_code}" "$POLYTECH_URL/internship/99999")
ERROR_STATUS3=$(echo "$ERROR_RESPONSE3" | tail -n 1)
if [ "$ERROR_STATUS3" = "404" ]; then
    print_result 0 "Correctly returned 404 for non-existent internship"
else
    print_result 1 "Should return 404 for non-existent internship, got: $ERROR_STATUS3"
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Test Summary${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "Created Students: $STUDENT_ID (Computer Science), $STUDENT2_ID (Business)"
echo -e "Created Offers: $OFFER_ID (Computer Science), $OFFER2_ID (Engineering)"
echo -e "Approved Registration ID: $INTERNSHIP_ID"
echo -e "Rejected Registration ID: $INTERNSHIP2_ID"
echo ""
echo -e "${GREEN}All tests completed!${NC}"
