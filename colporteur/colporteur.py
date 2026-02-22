#!/usr/bin/env python3
"""
Colporteur - News feeding script for MI8 service

This script connects to MI8 via gRPC and sends news items.
"""

import grpc
import sys
import os
from datetime import datetime, timezone

# Add proto directory to path
sys.path.insert(0, os.path.dirname(__file__))

from proto import news_pb2, news_pb2_grpc


def create_news_item(name, source, tags, city, country):
    """Create a news item with current timestamp"""
    return news_pb2.News(
        name=name,
        source=source,
        date=datetime.now(timezone.utc).isoformat(),
        tags=tags,
        city=city,
        country=country
    )


def send_news(mi8_host, news_items):
    """Send news items to MI8 service"""
    print(f"Connecting to MI8 at {mi8_host}...")
    
    with grpc.insecure_channel(mi8_host) as channel:
        stub = news_pb2_grpc.NewsServiceStub(channel)
        
        for news in news_items:
            try:
                request = news_pb2.CreateNewsRequest(news=news)
                response = stub.CreateNews(request)
                
                if response.success:
                    print(f"✓ Successfully sent: {news.name}")
                else:
                    print(f"✗ Failed to send {news.name}: {response.message}")
            except grpc.RpcError as e:
                print(f"✗ gRPC Error sending {news.name}: {e.code()} - {e.details()}")
            except Exception as e:
                print(f"✗ Error sending {news.name}: {e}")


def main():
    # Get MI8 host from environment or use default
    mi8_host = os.getenv("MI8_HOST", "localhost:50051")
    
    print("=" * 60)
    print("Colporteur - News Feed Script")
    print("=" * 60)
    
    # Sample news items to send
    news_items = [
        create_news_item(
            name="Barcelona Hosts International AI Summit",
            source="El País",
            tags=["AI", "technology", "conference", "innovation"],
            city="Barcelona",
            country="Spain"
        ),
        create_news_item(
            name="Amsterdam Green Transportation Initiative",
            source="NL Times",
            tags=["environment", "transportation", "sustainability"],
            city="Amsterdam",
            country="Netherlands"
        ),
        create_news_item(
            name="Tokyo Olympic Legacy Project Completed",
            source="Japan Today",
            tags=["sports", "infrastructure", "Olympics"],
            city="Tokyo",
            country="Japan"
        ),
        create_news_item(
            name="New York Affordable Housing Program Launched",
            source="New York Times",
            tags=["housing", "policy", "social"],
            city="New York",
            country="United States"
        ),
        create_news_item(
            name="Singapore Quantum Computing Research Breakthrough",
            source="Straits Times",
            tags=["science", "quantum", "research", "technology"],
            city="Singapore",
            country="Singapore"
        ),
    ]
    
    print(f"\nPreparing to send {len(news_items)} news items...")
    send_news(mi8_host, news_items)
    
    print("\n" + "=" * 60)
    print(f"Colporteur completed. Sent {len(news_items)} news items.")
    print("=" * 60)


if __name__ == "__main__":
    main()
