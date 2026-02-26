#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "MI8 gRPC Service Tests"

print_step "Step 7: MI8 gRPC Service - Get Latest News"

# Test getting latest news
echo "Getting latest 3 news from MI8..."
NEWS_RESPONSE=$(curl -s "$POLYTECH_URL/news?limit=3")
NEWS_COUNT=$(echo "$NEWS_RESPONSE" | jq -r '.count' 2>/dev/null)

if [ "$NEWS_COUNT" -ge 1 ]; then
    print_result 0 "Successfully retrieved $NEWS_COUNT news items"
    echo "$NEWS_RESPONSE" | jq '.' 2>/dev/null | head -20
else
    print_result 1 "Failed to retrieve news from MI8"
fi

# Verify news structure
FIRST_NEWS_NAME=$(echo "$NEWS_RESPONSE" | jq -r '.news[0].name' 2>/dev/null)
FIRST_NEWS_CITY=$(echo "$NEWS_RESPONSE" | jq -r '.news[0].city' 2>/dev/null)
if [ -n "$FIRST_NEWS_NAME" ] && [ -n "$FIRST_NEWS_CITY" ]; then
    print_result 0 "News data structure is valid (name: $FIRST_NEWS_NAME, city: $FIRST_NEWS_CITY)"
else
    print_result 1 "News data structure is invalid"
fi

print_step "Step 8: MI8 gRPC Service - Get News by City"

# Test getting news by city
echo "Getting Paris news from MI8..."
PARIS_NEWS=$(curl -s "$POLYTECH_URL/news/city/Paris?limit=5")
PARIS_COUNT=$(echo "$PARIS_NEWS" | jq -r '.count' 2>/dev/null)

if [ "$PARIS_COUNT" -ge 1 ]; then
    print_result 0 "Successfully retrieved $PARIS_COUNT Paris news items"
else
    print_result 1 "Failed to retrieve Paris news"
fi

# Verify all news are from Paris
ALL_PARIS=$(echo "$PARIS_NEWS" | jq -r '.news[].city' 2>/dev/null | grep -v "Paris" | wc -l)
if [ "$ALL_PARIS" -eq 0 ]; then
    print_result 0 "All returned news are correctly filtered for Paris"
else
    print_result 1 "Some news are not from Paris"
fi

print_step "Step 9: MI8 gRPC Service - Create News"

# Create a new news item
echo "Creating new news item via MI8..."
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
CREATE_NEWS_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/news" \
    -H "Content-Type: application/json" \
    -d "{
        \"name\": \"Test News - Integration Testing\",
        \"source\": \"Test Suite\",
        \"date\": \"$TIMESTAMP\",
        \"tags\": [\"testing\", \"integration\", \"automated\"],
        \"city\": \"TestCity\",
        \"country\": \"TestCountry\"
    }")

CREATE_SUCCESS=$(echo "$CREATE_NEWS_RESPONSE" | jq -r '.success' 2>/dev/null)
if [ "$CREATE_SUCCESS" = "true" ]; then
    print_result 0 "Successfully created news item"
    echo "$CREATE_NEWS_RESPONSE" | jq '.'
else
    print_result 1 "Failed to create news item"
fi

# Verify the created news appears in latest news
echo "Verifying created news appears in feed..."
sleep 1
VERIFY_NEWS=$(curl -s "$POLYTECH_URL/news?limit=1")
LATEST_NEWS_NAME=$(echo "$VERIFY_NEWS" | jq -r '.news[0].name' 2>/dev/null)

if [ "$LATEST_NEWS_NAME" = "Test News - Integration Testing" ]; then
    print_result 0 "Created news appears in latest feed"
else
    print_result 1 "Created news does not appear in latest feed (got: $LATEST_NEWS_NAME)"
fi

# Verify news appears when filtering by city
echo "Verifying created news can be filtered by city..."
CITY_FILTER=$(curl -s "$POLYTECH_URL/news/city/TestCity")
CITY_NEWS_COUNT=$(echo "$CITY_FILTER" | jq -r '.count' 2>/dev/null)

if [ "$CITY_NEWS_COUNT" -ge 1 ]; then
    print_result 0 "Created news appears when filtering by TestCity"
else
    print_result 1 "Created news does not appear in city filter"
fi

print_step "Step 10: MI8 gRPC Service - Edge Cases"

# Test with invalid limit
echo "Testing with limit=0 (should use default)..."
DEFAULT_NEWS=$(curl -s "$POLYTECH_URL/news?limit=0")
DEFAULT_COUNT=$(echo "$DEFAULT_NEWS" | jq -r '.count' 2>/dev/null)
if [ "$DEFAULT_COUNT" -ge 1 ]; then
    print_result 0 "Correctly handles limit=0 with default behavior"
else
    print_result 1 "Failed to handle limit=0"
fi

# Test with non-existent city
echo "Testing with non-existent city..."
NONEXIST_CITY=$(curl -s "$POLYTECH_URL/news/city/NonExistentCity12345")
NONEXIST_COUNT=$(echo "$NONEXIST_CITY" | jq -r '.count' 2>/dev/null)
if [ "$NONEXIST_COUNT" -eq 0 ]; then
    print_result 0 "Correctly returns empty list for non-existent city"
else
    print_result 1 "Should return empty list for non-existent city, got: $NONEXIST_COUNT"
fi

# Test with missing required fields
echo "Testing create news with missing fields..."
INVALID_CREATE=$(curl -s -w "\n%{http_code}" -X POST "$POLYTECH_URL/news" \
    -H "Content-Type: application/json" \
    -d "{
        \"name\": \"\",
        \"source\": \"Test\",
        \"date\": \"$TIMESTAMP\",
        \"tags\": [],
        \"city\": \"Test\",
        \"country\": \"TestCountry\"
    }")

INVALID_STATUS=$(echo "$INVALID_CREATE" | tail -n 1)
if [ "$INVALID_STATUS" = "500" ] || [ "$INVALID_STATUS" = "400" ]; then
    print_result 0 "Correctly rejects news with empty name"
else
    print_result 1 "Should reject news with empty name, got status: $INVALID_STATUS"
fi

echo ""
echo -e "${GREEN}MI8 gRPC tests completed!${NC}"
