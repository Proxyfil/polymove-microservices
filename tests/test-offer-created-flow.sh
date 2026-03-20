#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "Offer Created Event Flow Tests"

print_step "Step 16: Create students and offers for event flow"

TEST_RUN=$(date +%s)
CITY="OfferCity${TEST_RUN}"

STUDENT_CS_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/student" \
    -H "Content-Type: application/json" \
    -d '{
        "name": "Event",
        "firstname": "Alice",
        "domain": "Computer Science"
    }')
STUDENT_CS_ID=$(echo "$STUDENT_CS_RESPONSE" | jq -r '.student_id' 2>/dev/null)

STUDENT_BIZ_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/student" \
    -H "Content-Type: application/json" \
    -d '{
        "name": "Event",
        "firstname": "Bob",
        "domain": "Business"
    }')
STUDENT_BIZ_ID=$(echo "$STUDENT_BIZ_RESPONSE" | jq -r '.student_id' 2>/dev/null)

if [ -n "$STUDENT_CS_ID" ] && [ "$STUDENT_CS_ID" != "null" ] && [ -n "$STUDENT_BIZ_ID" ] && [ "$STUDENT_BIZ_ID" != "null" ]; then
    print_result 0 "Created test students ($STUDENT_CS_ID and $STUDENT_BIZ_ID)"
else
    print_result 1 "Failed to create test students"
    exit 1
fi

NOW_ISO=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

OFFER1_RESPONSE=$(curl -s -X POST "$ERASMUMU_URL/offer" \
    -H "Content-Type: application/json" \
    -d "{
        \"title\": \"Event Flow CS Offer\",
        \"link\": \"https://example.com/event-cs\",
        \"city\": \"${CITY}\",
        \"domain\": \"Computer Science\",
        \"salary\": 1300,
        \"startDate\": \"${NOW_ISO}\",
        \"endDate\": \"2026-12-31T00:00:00Z\",
        \"available\": true
    }")
OFFER1_ID=$(echo "$OFFER1_RESPONSE" | jq -r '.id' 2>/dev/null)

if [ -n "$OFFER1_ID" ] && [ "$OFFER1_ID" != "null" ]; then
    print_result 0 "Created first offer and published event ($OFFER1_ID)"
else
    print_result 1 "Failed to create first offer"
    exit 1
fi

OFFER2_RESPONSE=$(curl -s -X POST "$ERASMUMU_URL/offer" \
    -H "Content-Type: application/json" \
    -d "{
        \"title\": \"Event Flow Business Offer\",
        \"link\": \"https://example.com/event-biz\",
        \"city\": \"${CITY}\",
        \"domain\": \"Business\",
        \"salary\": 1100,
        \"startDate\": \"${NOW_ISO}\",
        \"endDate\": \"2026-12-31T00:00:00Z\",
        \"available\": true
    }")
OFFER2_ID=$(echo "$OFFER2_RESPONSE" | jq -r '.id' 2>/dev/null)

if [ -n "$OFFER2_ID" ] && [ "$OFFER2_ID" != "null" ]; then
    print_result 0 "Created second offer and published event ($OFFER2_ID)"
else
    print_result 1 "Failed to create second offer"
    exit 1
fi

# Wait for consumers (Polytech + MI8 + La Poste)
sleep 3

print_step "Step 17: Validate Polytech notifications"

CS_NOTIFICATIONS=$(curl -s "$POLYTECH_URL/students/$STUDENT_CS_ID/notifications")
CS_MATCH=$(echo "$CS_NOTIFICATIONS" | jq -r --arg oid "$OFFER1_ID" '.notifications[]? | select(.offerId == $oid) | .type' 2>/dev/null | head -1)
if [ "$CS_MATCH" = "new_offer" ]; then
    print_result 0 "Polytech stored notification for matching student domain"
else
    print_result 1 "Polytech missing notification for matching student"
fi

BIZ_NOTIFICATIONS=$(curl -s "$POLYTECH_URL/students/$STUDENT_BIZ_ID/notifications")
BIZ_MATCH=$(echo "$BIZ_NOTIFICATIONS" | jq -r --arg oid "$OFFER1_ID" '.notifications[]? | select(.offerId == $oid) | .id' 2>/dev/null | head -1)
if [ -z "$BIZ_MATCH" ]; then
    print_result 0 "Polytech did not notify non-matching student for first offer"
else
    print_result 1 "Polytech incorrectly notified non-matching student"
fi

CS_FIRST_NOTIFICATION_ID=$(echo "$CS_NOTIFICATIONS" | jq -r '.notifications[0].id' 2>/dev/null)
if [ -n "$CS_FIRST_NOTIFICATION_ID" ] && [ "$CS_FIRST_NOTIFICATION_ID" != "null" ]; then
    MARK_READ_RESPONSE=$(curl -s -X PUT "$POLYTECH_URL/notifications/$CS_FIRST_NOTIFICATION_ID/read")
    MARK_MESSAGE=$(echo "$MARK_READ_RESPONSE" | jq -r '.message' 2>/dev/null)

    UPDATED_NOTIFICATIONS=$(curl -s "$POLYTECH_URL/students/$STUDENT_CS_ID/notifications")
    READ_STATE=$(echo "$UPDATED_NOTIFICATIONS" | jq -r --argjson nid "$CS_FIRST_NOTIFICATION_ID" '.notifications[] | select(.id == $nid) | .read' 2>/dev/null | head -1)

    if [ "$MARK_MESSAGE" = "Notification marked as read" ] && [ "$READ_STATE" = "true" ]; then
        print_result 0 "Notification read endpoint works"
    else
        print_result 1 "Notification read endpoint failed"
    fi
else
    print_result 1 "No notification found to test read endpoint"
fi

print_step "Step 18: Validate MI8 city offer stats"

CITY_STATS=$(curl -s "$POLYTECH_URL/city-stats/$CITY")
TOTAL_OFFERS=$(echo "$CITY_STATS" | jq -r '.totalOffers' 2>/dev/null)
CS_DOMAIN_COUNT=$(echo "$CITY_STATS" | jq -r '.offersByDomain["computer science"] // 0' 2>/dev/null)
BIZ_DOMAIN_COUNT=$(echo "$CITY_STATS" | jq -r '.offersByDomain["business"] // 0' 2>/dev/null)

if [ "$TOTAL_OFFERS" -ge 2 ] && [ "$CS_DOMAIN_COUNT" -ge 1 ] && [ "$BIZ_DOMAIN_COUNT" -ge 1 ]; then
    print_result 0 "MI8 city stats updated from offer.created events"
else
    print_result 1 "MI8 city stats not updated correctly (total=$TOTAL_OFFERS, cs=$CS_DOMAIN_COUNT, biz=$BIZ_DOMAIN_COUNT)"
fi

echo ""
echo -e "${GREEN}Offer created flow tests completed!${NC}"
