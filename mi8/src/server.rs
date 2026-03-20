use tonic::{Request, Response, Status};

use crate::proto::news::news_service_server::NewsService;
use crate::proto::news::{
    CreateNewsRequest, CreateNewsResponse, GetCityScoreRequest, GetCityScoreResponse,
    GetCityStatsRequest, GetCityStatsResponse,
    GetLatestNewsInCityRequest, GetLatestNewsRequest, GetTopCitiesRequest,
    GetTopCitiesResponse, NewsListResponse,
};
use crate::repository::NewsRepository;

pub struct NewsServiceImpl<R: NewsRepository> {
    repository: R,
}

impl<R: NewsRepository> NewsServiceImpl<R> {
    pub fn new(repository: R) -> Self {
        NewsServiceImpl { repository }
    }
}

#[tonic::async_trait]
impl<R: NewsRepository + 'static> NewsService for NewsServiceImpl<R> {
    async fn get_latest_news(
        &self,
        request: Request<GetLatestNewsRequest>,
    ) -> Result<Response<NewsListResponse>, Status> {
        let req = request.into_inner();
        let limit = if req.limit <= 0 {
            10 // Default limit
        } else {
            req.limit as usize
        };

        let news = self.repository.get_latest_news(limit);

        Ok(Response::new(NewsListResponse { news }))
    }

    async fn get_latest_news_in_city(
        &self,
        request: Request<GetLatestNewsInCityRequest>,
    ) -> Result<Response<NewsListResponse>, Status> {
        let req = request.into_inner();
        
        if req.city.is_empty() {
            return Err(Status::invalid_argument("City cannot be empty"));
        }

        let limit = if req.limit <= 0 {
            10 // Default limit
        } else {
            req.limit as usize
        };

        let news = self.repository.get_latest_news_in_city(&req.city, limit);

        Ok(Response::new(NewsListResponse { news }))
    }

    async fn create_news(
        &self,
        request: Request<CreateNewsRequest>,
    ) -> Result<Response<CreateNewsResponse>, Status> {
        let req = request.into_inner();

        if let Some(news) = req.news {
            // Validate required fields
            if news.name.is_empty() {
                return Err(Status::invalid_argument("News name cannot be empty"));
            }
            if news.city.is_empty() {
                return Err(Status::invalid_argument("City cannot be empty"));
            }

            // Create the news item
            match self.repository.create_news(news) {
                Ok(_) => Ok(Response::new(CreateNewsResponse {
                    success: true,
                    message: "News created successfully".to_string(),
                })),
                Err(e) => Err(Status::internal(format!("Failed to create news: {}", e))),
            }
        } else {
            Err(Status::invalid_argument("News data is required"))
        }
    }
    
    async fn get_city_score(
        &self,
        request: Request<GetCityScoreRequest>,
    ) -> Result<Response<GetCityScoreResponse>, Status> {
        let req = request.into_inner();
        
        if req.city.is_empty() {
            return Err(Status::invalid_argument("City cannot be empty"));
        }
        
        match self.repository.get_city_score(&req.city) {
            Some(score) => Ok(Response::new(GetCityScoreResponse { score: Some(score) })),
            None => Err(Status::not_found(format!("No score found for city: {}", req.city))),
        }
    }
    
    async fn get_top_cities(
        &self,
        request: Request<GetTopCitiesRequest>,
    ) -> Result<Response<GetTopCitiesResponse>, Status> {
        let req = request.into_inner();
        let limit = if req.limit <= 0 {
            10 // Default limit
        } else {
            req.limit as usize
        };
        
        let cities = self.repository.get_top_cities(limit);
        Ok(Response::new(GetTopCitiesResponse { cities }))
    }

    async fn get_city_stats(
        &self,
        request: Request<GetCityStatsRequest>,
    ) -> Result<Response<GetCityStatsResponse>, Status> {
        let req = request.into_inner();

        if req.city.is_empty() {
            return Err(Status::invalid_argument("City cannot be empty"));
        }

        match self.repository.get_city_stats(&req.city) {
            Some(stats) => Ok(Response::new(GetCityStatsResponse { stats: Some(stats) })),
            None => Err(Status::not_found(format!("No city stats found for city: {}", req.city))),
        }
    }
}
