# PolyMove Microservices - Test Suite

This directory contains modular test scripts for the PolyMove microservices architecture.

## Test Structure

The tests are organized into separate files for better maintainability and faster execution:

### Test Files

- **`test-utils.sh`** - Shared utilities and functions used by all tests
- **`test-health.sh`** - Health check tests for all services
- **`test-internship.sh`** - Internship registration service tests (Steps 2-6)
- **`test-mi8-grpc.sh`** - MI8 gRPC service basic functionality tests (Steps 7-10)
- **`test-mi8-persistence.sh`** - MI8 Redis persistence tests (Step 11)
- **`test-colporteur.sh`** - Colporteur integration tests (Step 12)
- **`test-city-scoring.sh`** - City scoring system tests (Step 13)
- **`test-laposte.sh`** - La Poste event-driven integration tests (Steps 14-15)
- **`run-all-tests.sh`** - Main test runner (runs all tests)

## Running Tests

### Run All Tests (Sequential)

```bash
./tests/run-all-tests.sh
```

### Run All Tests (Parallel - Faster)

```bash
./tests/run-all-tests.sh --parallel
```

### Run Individual Test Suites

Run specific test suites independently:

```bash
# Health checks only
./tests/test-health.sh

# Internship service tests
./tests/test-internship.sh

# MI8 gRPC tests
./tests/test-mi8-grpc.sh

# MI8 persistence tests
./tests/test-mi8-persistence.sh

# Colporteur integration
./tests/test-colporteur.sh

# City scoring system
./tests/test-city-scoring.sh

# La Poste event flow
./tests/test-laposte.sh
```

## Test Coverage

### Total: 40 Tests

1. **Health Checks** (3 tests)
   - Polytech service health
   - Erasmumu service health
   - La Poste service health

2. **Internship Service** (9 tests)
   - Student creation
   - Offer creation
   - Matching domain registration (approved)
   - Non-matching domain registration (rejected)
   - Internship status retrieval
   - Edge cases (404 errors)

3. **MI8 gRPC Service** (10 tests)
   - Get latest news
   - Get news by city
   - Create news
   - News data validation
   - Edge cases (invalid inputs)

4. **MI8 Persistence** (3 tests)
   - Redis data persistence after restart
   - Specific news persistence
   - City filter persistence

5. **Colporteur Integration** (3 tests)
   - News feeding functionality
   - Barcelona news verification
   - Amsterdam news verification

6. **City Scoring System** (7 tests)
   - Positive tag scoring (innovation)
   - Negative tag scoring (crime)
   - Top cities endpoint
   - Score sorting validation
   - 404 handling

7. **La Poste Integration** (5 tests)
   - Student registration publishes event
   - Subscriber auto-creation from `student.registered`
   - Subscriber preference update
   - Subscriber delete/unsubscribe
   - Deleted subscriber returns 404

## Benefits of Modular Tests

1. **Faster Execution**: Run tests in parallel with `--parallel` flag
2. **Easier Debugging**: Run only the failing test suite
3. **Better Organization**: Logical grouping of related tests
4. **Maintainability**: Easier to update and extend individual test suites
5. **Reusability**: Shared utilities in `test-utils.sh`

## Prerequisites

- Docker and Docker Compose running
- All services started: `docker compose up -d`
- `jq` installed for JSON parsing
- `curl` for HTTP requests

## Example Output

```bash
$ ./tests/run-all-tests.sh
========================================
PolyMove Microservices - Full Test Suite
========================================

Running tests sequentially...

========================================
Health Checks
========================================
✓ PASS: Polytech service is healthy
✓ PASS: Erasmumu service is healthy

[... more test output ...]

========================================
All Tests Completed
========================================
Test suite execution finished!
```
