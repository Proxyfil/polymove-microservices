#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "City Scoring System Tests"

print_step "Step 13: City Scoring System Tests"

# Create unique city names for this test run to avoid score accumulation
TEST_RUN=$(date +%s)
TEST_CITY1="TestCity${TEST_RUN}_1"
TEST_CITY2="TestCity${TEST_RUN}_2"

# Create news with positive tags
echo "Creating news with innovation tag for ${TEST_CITY1}..."
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
INNOVATION_NEWS=$(curl -s -X POST "$POLYTECH_URL/news" \
    -H "Content-Type: application/json" \
    -d "{
        \"name\": \"${TEST_CITY1} Innovation Hub Launches\",
        \"source\": \"Tech Times\",
        \"date\": \"$TIMESTAMP\",
        \"tags\": [\"innovation\"],
        \"city\": \"${TEST_CITY1}\",
        \"country\": \"TestCountry\"
    }")

CREATE_SUCCESS=$(echo "$INNOVATION_NEWS" | jq -r '.success' 2>/dev/null)
if [ "$CREATE_SUCCESS" = "true" ]; then
    print_result 0 "Created news with innovation tag"
else
    print_result 1 "Failed to create news with innovation tag"
fi

# Check city score
sleep 1
echo "Checking ${TEST_CITY1} score..."
CITY_SCORE=$(curl -s "$POLYTECH_URL/city-score/${TEST_CITY1}")
SAFETY=$(echo "$CITY_SCORE" | jq -r '.safety' 2>/dev/null)
ECONOMY=$(echo "$CITY_SCORE" | jq -r '.economy' 2>/dev/null)
QOL=$(echo "$CITY_SCORE" | jq -r '.quality_of_life' 2>/dev/null)
CULTURE=$(echo "$CITY_SCORE" | jq -r '.culture' 2>/dev/null)

# Verify innovation tag impact: safety+20, economy+60, quality_of_life+30, culture+5
if [ "$SAFETY" -eq 1020 ] && [ "$ECONOMY" -eq 1060 ] && [ "$QOL" -eq 1030 ] && [ "$CULTURE" -eq 1005 ]; then
    print_result 0 "City score calculated correctly (safety:1020, economy:1060, qol:1030, culture:1005)"
else
    print_result 1 "City score incorrect (got safety:$SAFETY, economy:$ECONOMY, qol:$QOL, culture:$CULTURE)"
fi

# Create news with negative tags
echo "Creating news with crime tag for ${TEST_CITY2}..."
CRIME_NEWS=$(curl -s -X POST "$POLYTECH_URL/news" \
    -H "Content-Type: application/json" \
    -d "{
        \"name\": \"${TEST_CITY2} Crime Incident\",
        \"source\": \"News Daily\",
        \"date\": \"$TIMESTAMP\",
        \"tags\": [\"crime\"],
        \"city\": \"${TEST_CITY2}\",
        \"country\": \"TestCountry\"
    }")

CREATE_SUCCESS2=$(echo "$CRIME_NEWS" | jq -r '.success' 2>/dev/null)
if [ "$CREATE_SUCCESS2" = "true" ]; then
    print_result 0 "Created news with crime tag"
else
    print_result 1 "Failed to create news with crime tag"
fi

# Check city score with negative impact
sleep 1
CITY2_SCORE=$(curl -s "$POLYTECH_URL/city-score/${TEST_CITY2}")
SAFETY2=$(echo "$CITY2_SCORE" | jq -r '.safety' 2>/dev/null)
ECONOMY2=$(echo "$CITY2_SCORE" | jq -r '.economy' 2>/dev/null)
QOL2=$(echo "$CITY2_SCORE" | jq -r '.quality_of_life' 2>/dev/null)
CULTURE2=$(echo "$CITY2_SCORE" | jq -r '.culture' 2>/dev/null)

# Verify crime tag impact: safety-120, economy-50, quality_of_life-80, culture-40
if [ "$SAFETY2" -eq 880 ] && [ "$ECONOMY2" -eq 950 ] && [ "$QOL2" -eq 920 ] && [ "$CULTURE2" -eq 960 ]; then
    print_result 0 "Negative tags affect scores correctly (safety:880, economy:950, qol:920, culture:960)"
else
    print_result 1 "Negative tag impact incorrect (got safety:$SAFETY2, economy:$ECONOMY2, qol:$QOL2, culture:$CULTURE2)"
fi

# Test get top cities
echo "Testing top cities endpoint..."
TOP_CITIES=$(curl -s "$POLYTECH_URL/top-cities?limit=3")
TOP_COUNT=$(echo "$TOP_CITIES" | jq -r '.count' 2>/dev/null)

if [ "$TOP_COUNT" -ge 2 ]; then
    print_result 0 "Top cities endpoint returns results (count: $TOP_COUNT)"
else
    print_result 1 "Top cities endpoint failed (count: $TOP_COUNT)"
fi

# Verify cities are sorted by total score
FIRST_CITY=$(echo "$TOP_CITIES" | jq -r '.cities[0].city' 2>/dev/null)
FIRST_TOTAL=$(echo "$TOP_CITIES" | jq -r '.cities[0] | .safety + .economy + .quality_of_life + .culture' 2>/dev/null)
SECOND_TOTAL=$(echo "$TOP_CITIES" | jq -r '.cities[1] | .safety + .economy + .quality_of_life + .culture' 2>/dev/null)

if [ "$FIRST_TOTAL" -ge "$SECOND_TOTAL" ]; then
    print_result 0 "Cities correctly sorted by total score"
else
    print_result 1 "Cities not sorted correctly (first:$FIRST_TOTAL, second:$SECOND_TOTAL)"
fi

# Test non-existent city
echo "Testing non-existent city score..."
NONEXIST_SCORE=$(curl -s -w "\n%{http_code}" "$POLYTECH_URL/city-score/NonExistentCity99999")
NONEXIST_STATUS=$(echo "$NONEXIST_SCORE" | tail -n 1)

if [ "$NONEXIST_STATUS" -eq 404 ]; then
    print_result 0 "Correctly returns 404 for non-existent city score"
else
    print_result 1 "Should return 404 for non-existent city, got: $NONEXIST_STATUS"
fi

echo ""
echo -e "${GREEN}City scoring tests completed!${NC}"
echo "${TEST_CITY1}: Safety=$SAFETY, Economy=$ECONOMY, QoL=$QOL, Culture=$CULTURE"
echo "${TEST_CITY2}: Safety=$SAFETY2, Economy=$ECONOMY2, QoL=$QOL2, Culture=$CULTURE2"
echo "Top city: $FIRST_CITY (Total: $FIRST_TOTAL)"
