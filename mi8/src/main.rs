use std::env;
use tonic::transport::Server;

mod repository;
mod server;

// Include the generated proto code
pub mod proto {
    pub mod news {
        tonic::include_proto!("news");
    }
}

use crate::proto::news::news_service_server::NewsServiceServer;
use crate::repository::{ArrayNewsRepository, NewsRepository, RedisNewsRepository};
use crate::server::NewsServiceImpl;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Get port from environment or use default
    let port = env::var("PORT").unwrap_or_else(|_| "50051".to_string());
    let addr = format!("0.0.0.0:{}", port).parse()?;

    println!("MI8 gRPC Server starting on {}", addr);

    // Get Redis URL from environment
    let redis_url = env::var("REDIS_URL").unwrap_or_else(|_| "redis://127.0.0.1:6379".to_string());

    // Try to create Redis repository
    match RedisNewsRepository::new(&redis_url) {
        Ok(repo) => {
            println!("Connected to Redis at {}", redis_url);
            
            // Seed initial data if Redis is empty
            let news_count = repo.get_latest_news(1).len();
            if news_count == 0 {
                println!("Seeding initial data to Redis...");
                seed_initial_data(&repo)?;
            }
            
            // Create service
            let news_service = NewsServiceImpl::new(repo);

            // Start gRPC server
            Server::builder()
                .add_service(NewsServiceServer::new(news_service))
                .serve(addr)
                .await?;
        }
        Err(e) => {
            eprintln!("Failed to connect to Redis: {}. Falling back to in-memory storage.", e);
            let repo = ArrayNewsRepository::new();
            
            // Create service
            let news_service = NewsServiceImpl::new(repo);

            // Start gRPC server
            Server::builder()
                .add_service(NewsServiceServer::new(news_service))
                .serve(addr)
                .await?;
        }
    }

    Ok(())
}

fn seed_initial_data<R: crate::repository::NewsRepository>(repo: &R) -> Result<(), Box<dyn std::error::Error>> {
    use crate::proto::news::News;
    
    let initial_news = vec![
        News {
            name: "Paris Tech Hub Expansion".to_string(),
            source: "TechCrunch Europe".to_string(),
            date: "2026-02-19T10:00:00Z".to_string(),
            tags: vec!["technology".to_string(), "startups".to_string(), "economy".to_string()],
            city: "Paris".to_string(),
            country: "France".to_string(),
        },
        News {
            name: "London Housing Crisis Deepens".to_string(),
            source: "BBC News".to_string(),
            date: "2026-02-19T09:30:00Z".to_string(),
            tags: vec!["housing".to_string(), "economy".to_string(), "crisis".to_string()],
            city: "London".to_string(),
            country: "United Kingdom".to_string(),
        },
        News {
            name: "Berlin Cultural Festival Success".to_string(),
            source: "Deutsche Welle".to_string(),
            date: "2026-02-19T08:45:00Z".to_string(),
            tags: vec!["culture".to_string(), "festival".to_string(), "tourism".to_string()],
            city: "Berlin".to_string(),
            country: "Germany".to_string(),
        },
    ];

    for news in initial_news {
        repo.create_news(news)?;
    }

    println!("Initial data seeded successfully");
    Ok(())
}
