FROM python:3.11-alpine

# Set working directory
WORKDIR /app

# Install system dependencies required for psycopg2
RUN apk add --no-cache \
    postgresql-dev \
    gcc \
    python3-dev \
    musl-dev

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Generate gRPC Python code from proto files
RUN python -m grpc_tools.protoc -I./proto --python_out=./proto --grpc_python_out=./proto ./proto/news.proto

# Fix the import in generated files to use relative imports
RUN sed -i 's/^import news_pb2/from . import news_pb2/' /app/proto/news_pb2_grpc.py

# Expose port
EXPOSE 8080

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
