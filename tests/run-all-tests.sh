#!/bin/bash

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/test-utils.sh"

# Parse command-line arguments
PARALLEL=false
VERBOSE=false

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -p|--parallel) PARALLEL=true ;;
        -v|--verbose) VERBOSE=true ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  -p, --parallel    Run tests in parallel (faster but less readable output)"
            echo "  -v, --verbose     Show verbose output"
            echo "  -h, --help        Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                Run all tests sequentially"
            echo "  $0 --parallel     Run all tests in parallel"
            exit 0
            ;;
        *) echo "Unknown parameter: $1"; exit 1 ;;
    esac
    shift
done

print_header "PolyMove Microservices - Full Test Suite"

if [ "$PARALLEL" = true ]; then
    echo -e "${YELLOW}Running tests in parallel mode...${NC}"
    echo ""
    
    # Run tests in parallel
    bash "$SCRIPT_DIR/test-health.sh" > /tmp/test-health.log 2>&1 &
    PID_HEALTH=$!
    
    bash "$SCRIPT_DIR/test-internship.sh" > /tmp/test-internship.log 2>&1 &
    PID_INTERNSHIP=$!
    
    bash "$SCRIPT_DIR/test-mi8-grpc.sh" > /tmp/test-mi8-grpc.log 2>&1 &
    PID_MI8=$!
    
    # Wait for all background jobs
    wait $PID_HEALTH
    EXIT_HEALTH=$?
    
    wait $PID_INTERNSHIP
    EXIT_INTERNSHIP=$?
    
    wait $PID_MI8
    EXIT_MI8=$?
    
    # Run persistence test after gRPC tests complete
    bash "$SCRIPT_DIR/test-mi8-persistence.sh" > /tmp/test-persistence.log 2>&1
    EXIT_PERSISTENCE=$?
    
    # Run colporteur test
    bash "$SCRIPT_DIR/test-colporteur.sh" > /tmp/test-colporteur.log 2>&1
    EXIT_COLPORTEUR=$?
    
    # Run city scoring test
    bash "$SCRIPT_DIR/test-city-scoring.sh" > /tmp/test-city-scoring.log 2>&1
    EXIT_SCORING=$?

    # Run La Poste test
    bash "$SCRIPT_DIR/test-laposte.sh" > /tmp/test-laposte.log 2>&1
    EXIT_LAPOSTE=$?

    # Run offer.created flow test
    bash "$SCRIPT_DIR/test-offer-created-flow.sh" > /tmp/test-offer-created-flow.log 2>&1
    EXIT_OFFER_CREATED=$?
    
    # Display all outputs
    cat /tmp/test-health.log
    cat /tmp/test-internship.log
    cat /tmp/test-mi8-grpc.log
    cat /tmp/test-persistence.log
    cat /tmp/test-colporteur.log
    cat /tmp/test-city-scoring.log
    cat /tmp/test-laposte.log
    cat /tmp/test-offer-created-flow.log
    
    # Clean up log files
    rm -f /tmp/test-*.log
    
    echo ""
    print_header "Test Results Summary"
    [ $EXIT_HEALTH -eq 0 ] && echo -e "${GREEN}✓${NC} Health checks passed" || echo -e "${RED}✗${NC} Health checks failed"
    [ $EXIT_INTERNSHIP -eq 0 ] && echo -e "${GREEN}✓${NC} Internship tests passed" || echo -e "${RED}✗${NC} Internship tests failed"
    [ $EXIT_MI8 -eq 0 ] && echo -e "${GREEN}✓${NC} MI8 gRPC tests passed" || echo -e "${RED}✗${NC} MI8 gRPC tests failed"
    [ $EXIT_PERSISTENCE -eq 0 ] && echo -e "${GREEN}✓${NC} Persistence tests passed" || echo -e "${RED}✗${NC} Persistence tests failed"
    [ $EXIT_COLPORTEUR -eq 0 ] && echo -e "${GREEN}✓${NC} Colporteur tests passed" || echo -e "${RED}✗${NC} Colporteur tests failed"
    [ $EXIT_SCORING -eq 0 ] && echo -e "${GREEN}✓${NC} City scoring tests passed" || echo -e "${RED}✗${NC} City scoring tests failed"
    [ $EXIT_LAPOSTE -eq 0 ] && echo -e "${GREEN}✓${NC} La Poste tests passed" || echo -e "${RED}✗${NC} La Poste tests failed"
    [ $EXIT_OFFER_CREATED -eq 0 ] && echo -e "${GREEN}✓${NC} Offer created flow tests passed" || echo -e "${RED}✗${NC} Offer created flow tests failed"
    
else
    echo -e "${YELLOW}Running tests sequentially...${NC}"
    echo ""
    
    # Run tests sequentially
    bash "$SCRIPT_DIR/test-health.sh"
    bash "$SCRIPT_DIR/test-internship.sh"
    bash "$SCRIPT_DIR/test-mi8-grpc.sh"
    bash "$SCRIPT_DIR/test-mi8-persistence.sh"
    bash "$SCRIPT_DIR/test-colporteur.sh"
    bash "$SCRIPT_DIR/test-city-scoring.sh"
    bash "$SCRIPT_DIR/test-laposte.sh"
    bash "$SCRIPT_DIR/test-offer-created-flow.sh"
fi

echo ""
print_header "All Tests Completed"
echo -e "${GREEN}Test suite execution finished!${NC}"
