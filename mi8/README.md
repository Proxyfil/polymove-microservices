# MI8 - Intelligence News Service

MI8 is the intelligence service of Polymove. It collects, stores, and exposes news about cities around the world using gRPC.

## Features

- gRPC server exposing news data
- Repository pattern for data storage
- In-memory ArrayNewsRepository with test data

## gRPC Methods

### GetLatestNews
Retrieve the latest news with a limit.

**Request:**
```protobuf
message GetLatestNewsRequest {
    int32 limit = 1;
}
```

**Response:**
```protobuf
message NewsListResponse {
    repeated News news = 1;
}
```

### GetLatestNewsInCity
Retrieve the latest news for a specific city.

**Request:**
```protobuf
message GetLatestNewsInCityRequest {
    string city = 1;
    int32 limit = 2;
}
```

**Response:**
```protobuf
message NewsListResponse {
    repeated News news = 1;
}
```

## Data Model

```protobuf
message News {
    string name = 1;
    string source = 2;
    string date = 3;  // ISO 8601 timestamp
    repeated string tags = 4;
    string city = 5;
    string country = 6;
}
```

## Running the Service

```bash
cargo build --release
cargo run
```

Or with Docker:

```bash
docker build -t mi8 .
docker run -p 50051:50051 mi8
```

## Environment Variables

- `PORT`: gRPC server port (default: 50051)
