#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

print_header "Health Checks"

print_step "Step 1: Health Checks"

# Check Polytech health
curl -s "$POLYTECH_URL/health" > /dev/null 2>&1
print_result $? "Polytech service is healthy"

# Check Erasmumu health
curl -s "$ERASMUMU_URL/health" > /dev/null 2>&1
print_result $? "Erasmumu service is healthy"

# Check La Poste health
curl -s "$LAPOSTE_URL/health" > /dev/null 2>&1
print_result $? "La Poste service is healthy"

echo ""
echo -e "${GREEN}Health checks completed!${NC}"
