# PolyMove Microservices

A microservices architecture for managing international student mobility, internship registrations, and news aggregation.

## Architecture

### Services

1. **Polytech Service** (Python/FastAPI)
   - Student management
   - Internship registration coordination
   - News consumption via gRPC
   - Database: PostgreSQL

2. **Erasmumu Service** (Go/Gin)
   - Internship offer management
   - Domain-based offer filtering
   - Database: MongoDB

3. **MI8 Service** (Rust/Tonic)
   - gRPC news service
   - News aggregation and filtering
   - Database: Redis (persistent storage)

4. **La Poste Service** (Python/FastAPI)
  - Student subscriber registry for notifications
  - Consumes `student.registered` events from RabbitMQ
  - Exposes REST API to manage notification preferences

### Communication

- **HTTP/REST**: Polytech ↔ Erasmumu
- **gRPC**: Polytech → MI8
- **RabbitMQ queue (`news.created`)**: Colporteur → MI8
- **RabbitMQ queue (`student.registered`)**: Polytech → La Poste

## Features

### Internship Registration

- Students register for internship offers
- Automatic domain validation (student domain must match offer domain)
- Status: `approved` or `rejected` based on domain matching

**Endpoints:**
```bash
POST /internship - Register student for offer
GET /internship/{id} - Get registration status
```

### News Service (MI8)

- Retrieve latest news globally or by city
- Create new news items
- Persistent storage with Redis
- Efficient chronological ordering using sorted sets

**gRPC Methods:**
- `GetLatestNews(limit)` - Get N latest news
- `GetLatestNewsInCity(city, limit)` - Get N latest news for specific city
- `CreateNews(news)` - Add new news item

**REST Endpoints (via Polytech):**
```bash
GET /news?limit=N - Get latest news
GET /news/city/{city}?limit=N - Get news by city
POST /news - Create news
```

### Colporteur

News feeding tool that publishes sample `news.created` events to RabbitMQ (TypeScript/Node.js).

MI8 consumes `news.created`, stores news in Redis, and updates city scores.

```bash
docker compose --profile tools run --rm colporteur
```

Sends news from Barcelona, Amsterdam, Tokyo, New York, and Singapore.

### La Poste

Notification preference service that listens to student registration events.

- Polytech publishes `student.registered` after `POST /student`
- La Poste consumes the event and creates a subscriber profile

**Endpoints:**
```bash
GET /subscribers/{studentId}    - Get subscriber preferences
PUT /subscribers/{studentId}    - Update preferences (channel/contact/enabled/domain)
DELETE /subscribers/{studentId} - Unsubscribe from notifications
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- jq (for tests)

### Start Services

```bash
# Start all services
docker compose up -d

# Build and start (if code changes)
docker compose up -d --build
```

### Run Tests

The test suite is now modular and can run tests individually or all together:

```bash
# Run all tests (sequential)
./run-tests.sh

# Run all tests in parallel (faster)
./run-tests.sh --parallel

# Run individual test suites
./tests/test-health.sh              # Health checks only
./tests/test-internship.sh          # Internship service tests
./tests/test-mi8-grpc.sh           # MI8 gRPC tests
./tests/test-mi8-persistence.sh    # Redis persistence tests
./tests/test-colporteur.sh         # Colporteur integration
./tests/test-city-scoring.sh       # City scoring system
./tests/test-laposte.sh            # La Poste event-driven flow
```

See [tests/README.md](tests/README.md) for detailed test documentation.

**Test Coverage:** 40 tests across 7 test suites
- Health checks (3 tests)
- Internship service (9 tests)
- MI8 gRPC service (10 tests)
- MI8 persistence (3 tests)
- Colporteur integration (3 tests)
- City scoring system (7 tests)
- La Poste integration (5 tests)

**Benefits of modular tests:**
- ⚡ Faster execution with parallel mode
- 🎯 Run only the tests you need
- 📦 Better organization and maintainability
- 🔍 Easier debugging of failures

### Stop Services

```bash
docker compose down

# Remove volumes (clean slate)
docker compose down -v
```

## Service URLs

- Polytech: http://localhost:8080
- Erasmumu: http://localhost:8081
- MI8 gRPC: localhost:50051
- La Poste: http://localhost:8082
- RabbitMQ AMQP: localhost:5672
- RabbitMQ UI: http://localhost:15672
- PostgreSQL: localhost:5432
- MongoDB: localhost:27017
- Redis: localhost:6379

## Data Persistence

All data is persisted in Docker volumes:
- `postgres_data`: Student and internship data
- `mongodb_data`: Offer data
- `redis_data`: News data (survives service restarts)

## Redis Architecture

MI8 uses Redis sorted sets for efficient news storage and retrieval:

- **Global index**: `news:all` - All news sorted by timestamp
- **City indexes**: `news:city:{city}` - City-specific news
- **Storage**: `news:{uuid}` - Individual news items as JSON

See [mi8/REDIS_ARCHITECTURE.md](mi8/REDIS_ARCHITECTURE.md) for details.

## Development

### Add News via Polytech API

```bash
curl -X POST http://localhost:8080/news \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Tech Conference 2026",
    "source": "Tech Weekly",
    "date": "2026-02-19T12:00:00Z",
    "tags": ["technology", "conference"],
    "city": "Paris",
    "country": "France"
  }'
```

### Query News

```bash
# Latest 5 news
curl http://localhost:8080/news?limit=5

# Paris news
curl http://localhost:8080/news/city/Paris?limit=5
```

### Register Student for Internship

```bash
# Create student
curl -X POST http://localhost:8080/students \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "domain": "Computer Science"}'

# Create offer (via Erasmumu)
curl -X POST http://localhost:8081/offers \
  -H "Content-Type: application/json" \
  -d '{"title": "Backend Developer", "domain": "Computer Science", "description": "..."}'

# Register for internship
curl -X POST http://localhost:8080/internship \
  -H "Content-Type: application/json" \
  -d '{"student_id": 1, "offer_id": "..."}'
```

## Monitoring Redis

```bash
# Connect to Redis CLI
docker exec -it mi8-redis redis-cli

# View all news
KEYS news:*

# View latest news IDs
ZREVRANGE news:all 0 9

# View Barcelona news
ZREVRANGE news:city:Barcelona 0 -1 WITHSCORES

# Get specific news
GET news:{uuid}
```

## Troubleshooting

### Services won't start

```bash
# Check logs
docker compose logs -f [service-name]

# Restart specific service
docker compose restart [service-name]
```

### Redis connection failed

MI8 automatically falls back to in-memory storage if Redis is unavailable. Check:

```bash
docker compose logs mi8-service
```

### Tests failing

Ensure all services are healthy:

```bash
curl http://localhost:8080/health
curl http://localhost:8081/health
```

## License

MIT
