#!/bin/bash
# Script to generate Python gRPC code from proto files

python -m grpc_tools.protoc -I./proto --python_out=./proto --grpc_python_out=./proto ./proto/news.proto
