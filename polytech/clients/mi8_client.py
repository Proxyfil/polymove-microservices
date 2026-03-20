import grpc
from proto import news_pb2
from proto import news_pb2_grpc
import os
from typing import List, Optional

class MI8Client:
    """Client for communicating with MI8 gRPC service"""
    
    def __init__(self, host: Optional[str] = None):
        """
        Initialize MI8 gRPC client
        
        Args:
            host: MI8 service host (default: from env MI8_HOST or 'mi8-service:50051')
        """
        if host is None:
            host = os.getenv("MI8_HOST", "mi8-service:50051")
        
        self.host = host
        self.channel = None
        self.stub = None
    
    def connect(self):
        """Establish connection to MI8 service"""
        self.channel = grpc.insecure_channel(self.host)
        self.stub = news_pb2_grpc.NewsServiceStub(self.channel)
    
    def close(self):
        """Close the connection"""
        if self.channel:
            self.channel.close()
    
    def get_latest_news(self, limit: int = 10) -> List[dict]:
        """
        Get the latest news from MI8
        
        Args:
            limit: Maximum number of news items to retrieve
            
        Returns:
            List of news items as dictionaries
        """
        if not self.stub:
            self.connect()
        
        request = news_pb2.GetLatestNewsRequest(limit=limit)
        response = self.stub.GetLatestNews(request)
        
        # Convert protobuf response to list of dicts
        news_list = []
        for news_item in response.news:
            news_list.append({
                "name": news_item.name,
                "source": news_item.source,
                "date": news_item.date,
                "tags": list(news_item.tags),
                "city": news_item.city,
                "country": news_item.country
            })
        
        return news_list
    
    def get_latest_news_in_city(self, city: str, limit: int = 10) -> List[dict]:
        """
        Get the latest news for a specific city from MI8
        
        Args:
            city: City name to filter news
            limit: Maximum number of news items to retrieve
            
        Returns:
            List of news items as dictionaries
        """
        if not self.stub:
            self.connect()
        
        request = news_pb2.GetLatestNewsInCityRequest(city=city, limit=limit)
        response = self.stub.GetLatestNewsInCity(request)
        
        # Convert protobuf response to list of dicts
        news_list = []
        for news_item in response.news:
            news_list.append({
                "name": news_item.name,
                "source": news_item.source,
                "date": news_item.date,
                "tags": list(news_item.tags),
                "city": news_item.city,
                "country": news_item.country
            })
        
        return news_list
    
    def create_news(self, name: str, source: str, date: str, tags: List[str], city: str, country: str) -> dict:
        """
        Create a new news item in MI8
        
        Args:
            name: News headline
            source: News source
            date: ISO 8601 timestamp
            tags: List of tags
            city: City name
            country: Country name
            
        Returns:
            Response with success status and message
        """
        if not self.stub:
            self.connect()
        
        # Create News message
        news = news_pb2.News(
            name=name,
            source=source,
            date=date,
            tags=tags,
            city=city,
            country=country
        )
        
        request = news_pb2.CreateNewsRequest(news=news)
        response = self.stub.CreateNews(request)
        
        return {
            "success": response.success,
            "message": response.message
        }
    
    def get_city_score(self, city: str) -> Optional[dict]:
        """
        Get the score for a specific city from MI8
        
        Args:
            city: City name
            
        Returns:
            City score as a dictionary or None if not found
        """
        if not self.stub:
            self.connect()
        
        try:
            request = news_pb2.GetCityScoreRequest(city=city)
            response = self.stub.GetCityScore(request)
            
            if response.score:
                return {
                    "city": response.score.city,
                    "country": response.score.country,
                    "safety": response.score.safety,
                    "economy": response.score.economy,
                    "quality_of_life": response.score.quality_of_life,
                    "culture": response.score.culture,
                    "last_updated": response.score.last_updated
                }
            return None
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise
    
    def get_top_cities(self, limit: int = 10) -> List[dict]:
        """
        Get the top cities by score from MI8
        
        Args:
            limit: Maximum number of cities to retrieve
            
        Returns:
            List of city scores as dictionaries
        """
        if not self.stub:
            self.connect()
        
        request = news_pb2.GetTopCitiesRequest(limit=limit)
        response = self.stub.GetTopCities(request)
        
        # Convert protobuf response to list of dicts
        cities = []
        for city_score in response.cities:
            cities.append({
                "city": city_score.city,
                "country": city_score.country,
                "safety": city_score.safety,
                "economy": city_score.economy,
                "quality_of_life": city_score.quality_of_life,
                "culture": city_score.culture,
                "last_updated": city_score.last_updated
            })
        
        return cities

    def get_city_stats(self, city: str) -> Optional[dict]:
        """
        Get offer-related city stats for a specific city from MI8.

        Args:
            city: City name

        Returns:
            City stats dictionary or None if not found
        """
        if not self.stub:
            self.connect()

        try:
            request = news_pb2.GetCityStatsRequest(city=city)
            response = self.stub.GetCityStats(request)

            if response.stats:
                return {
                    "city": response.stats.city,
                    "totalOffers": response.stats.total_offers,
                    "offersByDomain": dict(response.stats.offers_by_domain),
                    "lastOfferDate": response.stats.last_offer_date,
                }
            return None
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise
    
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
