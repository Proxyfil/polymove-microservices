# MI8 Redis Storage Architecture

## Overview

The MI8 service uses Redis for persistent news storage with an efficient sorted sets structure for chronological ordering and city-based filtering.

## Data Structure

### News Storage

Each news item is stored as a JSON string with a unique UUID key:
```
Key: news:{uuid}
Value: JSON serialized NewsData
```

Example:
```json
{
  "name": "Barcelona Hosts International AI Summit",
  "source": "El País",
  "date": "2026-02-19T11:16:57+00:00",
  "tags": ["technology", "ai", "summit"],
  "city": "Barcelona",
  "country": "Spain"
}
```

### Indexing

Two types of sorted sets are used for efficient querying:

#### 1. Global Index
```
Key: news:all
Type: Sorted Set
Score: Unix timestamp (from news.date)
Members: news:{uuid} keys
```

This enables efficient retrieval of latest news across all cities.

#### 2. City-Specific Indexes
```
Key: news:city:{city_name}
Type: Sorted Set
Score: Unix timestamp (from news.date)
Members: news:{uuid} keys
```

This enables efficient retrieval of news filtered by city.

## Operations

### Creating News

1. Generate UUID for the news item
2. Serialize news to JSON
3. Store JSON at key `news:{uuid}`
4. Add key to global sorted set `news:all` with timestamp score
5. Add key to city-specific sorted set `news:city:{city}` with timestamp score

### Retrieving Latest News

1. Query sorted set `news:all` with ZREVRANGE (descending order)
2. Retrieve top N members
3. Fetch full news data for each member using MGET
4. Deserialize JSON and return

### Retrieving News by City

1. Query sorted set `news:city:{city}` with ZREVRANGE
2. Retrieve top N members
3. Fetch full news data using MGET
4. Deserialize JSON and return

## Implementation Details

### Sync Trait with Async Redis

The `NewsRepository` trait uses synchronous methods, but Redis operations are async. This is handled using:

```rust
tokio::task::block_in_place(|| {
    tokio::runtime::Handle::current().block_on(async {
        // async Redis operations here
    })
})
```

This allows async Redis calls within the sync trait context without blocking the Tokio runtime.

### Fallback Strategy

If Redis connection fails on startup, the service falls back to `ArrayNewsRepository` (in-memory storage):

```rust
match RedisNewsRepository::new(&redis_url) {
    Ok(repo) => { /* Use Redis */ }
    Err(e) => { 
        eprintln!("Failed to connect to Redis. Falling back to in-memory storage.");
        /* Use ArrayNewsRepository */ 
    }
}
```

## Performance Characteristics

- **Insert**: O(log N) - Sorted set insertion
- **Get Latest N**: O(log N + N) - ZREVRANGE + MGET
- **Get by City**: O(log M + M) where M is city-specific news count

## Docker Configuration

Redis service is defined in `docker-compose.yml`:

```yaml
redis:
  image: redis:7-alpine
  volumes:
    - redis_data:/data
  networks:
    - polymove-network
```

Volume ensures data persists across container restarts.

## Environment Variables

- `REDIS_URL`: Redis connection string (default: `redis://redis:6379`)
- `PORT`: gRPC server port (default: `50051`)

## Testing Persistence

The test suite (`tests.sh`) includes persistence tests:

1. **Step 11**: Restart MI8 and verify news count remains consistent
2. **Step 12**: Run Colporteur to add news and verify integration

## Colporteur Integration

Colporteur is a standalone script that feeds news into MI8 via gRPC:

```bash
docker compose --profile tools run --rm colporteur
```

This sends 5 sample news items from different cities (Barcelona, Amsterdam, Tokyo, New York, Singapore).

## Monitoring

Check Redis contents:

```bash
# Connect to Redis CLI
docker exec -it mi8-redis redis-cli

# View all news keys
KEYS news:*

# View global sorted set
ZREVRANGE news:all 0 -1 WITHSCORES

# View city-specific set
ZREVRANGE news:city:Barcelona 0 -1 WITHSCORES

# Get specific news
GET news:{uuid}
```

## Error Handling

- Connection failures: Fallback to in-memory storage
- Serialization errors: Logged and skipped
- Missing keys: Returns empty list
- Invalid timestamps: Uses current time as fallback
