#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "La Poste Integration Tests"

print_step "Step 14: student.registered publication and La Poste subscription"

# Create a student via Polytech (should publish student.registered)
CREATE_STUDENT_RESPONSE=$(curl -s -X POST "$POLYTECH_URL/student" \
    -H "Content-Type: application/json" \
    -d '{
        "firstname": "La",
        "name": "PosteTester",
        "domain": "Computer Science"
    }')

STUDENT_ID=$(echo "$CREATE_STUDENT_RESPONSE" | jq -r '.student_id' 2>/dev/null)

if [ -n "$STUDENT_ID" ] && [ "$STUDENT_ID" != "null" ]; then
    print_result 0 "Student created with ID: $STUDENT_ID"
else
    print_result 1 "Failed to create student for La Poste flow"
    echo "$CREATE_STUDENT_RESPONSE" | jq '.' 2>/dev/null
    exit 1
fi

# Give consumer time to process event
sleep 2

SUBSCRIBER_RESPONSE=$(curl -s -w "\n%{http_code}" "$LAPOSTE_URL/subscribers/$STUDENT_ID")
SUBSCRIBER_BODY=$(echo "$SUBSCRIBER_RESPONSE" | head -n -1)
SUBSCRIBER_STATUS=$(echo "$SUBSCRIBER_RESPONSE" | tail -n 1)

if [ "$SUBSCRIBER_STATUS" = "200" ]; then
    SUBSCRIBER_DOMAIN=$(echo "$SUBSCRIBER_BODY" | jq -r '.domain' 2>/dev/null)
    if [ "$SUBSCRIBER_DOMAIN" = "Computer Science" ]; then
        print_result 0 "La Poste consumed student.registered and created subscriber"
    else
        print_result 1 "Subscriber created but with incorrect domain: $SUBSCRIBER_DOMAIN"
    fi
else
    print_result 1 "La Poste did not create subscriber from event (status: $SUBSCRIBER_STATUS)"
fi

print_step "Step 15: Update and delete subscriber preferences"

UPDATE_RESPONSE=$(curl -s -X PUT "$LAPOSTE_URL/subscribers/$STUDENT_ID" \
    -H "Content-Type: application/json" \
    -d '{
        "channel": "discord",
        "contact": "laposte_tester#1337",
        "enabled": true
    }')

UPDATED_CHANNEL=$(echo "$UPDATE_RESPONSE" | jq -r '.channel' 2>/dev/null)
UPDATED_CONTACT=$(echo "$UPDATE_RESPONSE" | jq -r '.contact' 2>/dev/null)

if [ "$UPDATED_CHANNEL" = "discord" ] && [ "$UPDATED_CONTACT" = "laposte_tester#1337" ]; then
    print_result 0 "Successfully updated subscriber preferences"
else
    print_result 1 "Failed to update subscriber preferences"
fi

DELETE_STATUS=$(curl -s -o /dev/null -w "%{http_code}" -X DELETE "$LAPOSTE_URL/subscribers/$STUDENT_ID")
if [ "$DELETE_STATUS" = "200" ]; then
    print_result 0 "Successfully unsubscribed student"
else
    print_result 1 "Failed to unsubscribe student (status: $DELETE_STATUS)"
fi

AFTER_DELETE_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$LAPOSTE_URL/subscribers/$STUDENT_ID")
if [ "$AFTER_DELETE_STATUS" = "404" ]; then
    print_result 0 "Deleted subscriber is no longer accessible"
else
    print_result 1 "Subscriber should be deleted but GET returned status: $AFTER_DELETE_STATUS"
fi

echo ""
echo -e "${GREEN}La Poste integration tests completed!${NC}"
