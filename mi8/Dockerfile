# Build stage
FROM rustlang/rust:nightly-alpine AS builder

# Install build dependencies
RUN apk add --no-cache musl-dev protobuf-dev protobuf

WORKDIR /app

# Copy all source code
COPY . .

# Build the application
RUN cargo build --release

# Runtime stage
FROM alpine:latest

RUN apk add --no-cache ca-certificates

WORKDIR /app

# Copy the binary from builder
COPY --from=builder /app/target/release/mi8 /app/mi8

# Expose gRPC port
EXPOSE 50051

CMD ["/app/mi8"]
