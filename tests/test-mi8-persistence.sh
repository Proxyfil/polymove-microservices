#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "MI8 Redis Persistence Tests"

print_step "Step 11: MI8 Redis Persistence Tests"

# Count current news
echo "Getting current news count..."
BEFORE_COUNT=$(curl -s "$POLYTECH_URL/news?limit=100" | jq -r '.count' 2>/dev/null)
echo "Current news count: $BEFORE_COUNT"

# Restart MI8 service to verify Redis persistence
echo "Restarting MI8 service to test Redis persistence..."
docker compose restart mi8-service > /dev/null 2>&1
sleep 5

# Check if news are still available after restart
echo "Checking news after restart..."
AFTER_RESTART=$(curl -s "$POLYTECH_URL/news?limit=100")
AFTER_COUNT=$(echo "$AFTER_RESTART" | jq -r '.count' 2>/dev/null)

if [ "$AFTER_COUNT" = "$BEFORE_COUNT" ]; then
    print_result 0 "News persisted after MI8 service restart (count: $AFTER_COUNT)"
else
    print_result 1 "News count changed after restart (before: $BEFORE_COUNT, after: $AFTER_COUNT)"
fi

# Verify specific news still exists
echo "Verifying specific test news persisted..."
PERSISTED_NEWS=$(curl -s "$POLYTECH_URL/news?limit=100" | jq -r '.news[] | select(.name == "Test News - Integration Testing") | .name' 2>/dev/null | head -1)
if [ "$PERSISTED_NEWS" = "Test News - Integration Testing" ]; then
    print_result 0 "Specific test news item persisted correctly"
else
    print_result 1 "Test news item not found after restart"
fi

# Verify city filter still works after restart
echo "Verifying city filtering after restart..."
CITY_AFTER=$(curl -s "$POLYTECH_URL/news/city/TestCity")
CITY_AFTER_COUNT=$(echo "$CITY_AFTER" | jq -r '.count' 2>/dev/null)

if [ "$CITY_AFTER_COUNT" -ge 1 ]; then
    print_result 0 "City filtering works correctly after restart"
else
    print_result 1 "City filtering failed after restart"
fi

echo ""
echo -e "${GREEN}MI8 persistence tests completed!${NC}"
echo "News count: $AFTER_COUNT (persisted after restart)"
