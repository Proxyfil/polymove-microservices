#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "Colporteur Integration Test"

print_step "Step 12: Colporteur Integration Test"

# Get current count before running Colporteur
BEFORE_COUNT=$(curl -s "$POLYTECH_URL/news?limit=100" | jq -r '.count' 2>/dev/null)

# Run Colporteur to add news
echo "Running Colporteur to feed news..."
docker compose --profile tools run --rm colporteur > /dev/null 2>&1
sleep 2

# Check if Colporteur news were added
AFTER_COLPORTEUR=$(curl -s "$POLYTECH_URL/news?limit=100")
COLPORTEUR_COUNT=$(echo "$AFTER_COLPORTEUR" | jq -r '.count' 2>/dev/null)

if [ "$COLPORTEUR_COUNT" -gt "$BEFORE_COUNT" ]; then
    print_result 0 "Colporteur successfully added news (count increased from $BEFORE_COUNT to $COLPORTEUR_COUNT)"
else
    print_result 1 "Colporteur did not add news (count stayed at $COLPORTEUR_COUNT)"
fi

# Verify specific Colporteur news exists
echo "Verifying Colporteur added specific news..."

# Check for Barcelona news
BARCELONA_NEWS=$(echo "$AFTER_COLPORTEUR" | jq -r '.news[] | select(.city == "Barcelona") | .name' 2>/dev/null | head -1)
if [ -n "$BARCELONA_NEWS" ]; then
    print_result 0 "Colporteur news from Barcelona found: $BARCELONA_NEWS"
else
    print_result 1 "No Barcelona news found from Colporteur"
fi

# Check for Amsterdam news
AMSTERDAM_NEWS=$(echo "$AFTER_COLPORTEUR" | jq -r '.news[] | select(.city == "Amsterdam") | .name' 2>/dev/null | head -1)
if [ -n "$AMSTERDAM_NEWS" ]; then
    print_result 0 "Colporteur news from Amsterdam found: $AMSTERDAM_NEWS"
else
    print_result 1 "No Amsterdam news found from Colporteur"
fi

echo ""
echo -e "${GREEN}Colporteur integration test completed!${NC}"
echo "News count after Colporteur: $COLPORTEUR_COUNT"
