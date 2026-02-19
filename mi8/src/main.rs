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
use crate::repository::ArrayNewsRepository;
use crate::server::NewsServiceImpl;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Get port from environment or use default
    let port = env::var("PORT").unwrap_or_else(|_| "50051".to_string());
    let addr = format!("0.0.0.0:{}", port).parse()?;

    println!("MI8 gRPC Server starting on {}", addr);

    // Create repository with test data
    let repository = ArrayNewsRepository::new();

    // Create service
    let news_service = NewsServiceImpl::new(repository);

    // Start gRPC server
    Server::builder()
        .add_service(NewsServiceServer::new(news_service))
        .serve(addr)
        .await?;

    Ok(())
}
