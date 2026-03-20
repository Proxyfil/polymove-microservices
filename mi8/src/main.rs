use std::env;
use futures_util::stream::StreamExt;
use lapin::{
    options::{
        BasicAckOptions, BasicConsumeOptions, BasicNackOptions, ExchangeDeclareOptions,
        QueueBindOptions, QueueDeclareOptions,
    },
    types::FieldTable,
    Connection, ConnectionProperties, ExchangeKind,
};
use serde::Deserialize;
use tokio::time::{sleep, Duration};
use tokio_amqp::*;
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
use crate::proto::news::News;
use crate::repository::{ArrayNewsRepository, NewsRepository, RedisNewsRepository};
use crate::server::NewsServiceImpl;

#[derive(Debug, Deserialize)]
struct NewsCreatedEvent {
    name: String,
    source: String,
    date: String,
    tags: Vec<String>,
    city: String,
    country: String,
}

#[derive(Debug, Deserialize)]
struct OfferCreatedEvent {
    #[serde(rename = "offerId")]
    offer_id: String,
    title: String,
    city: String,
    domain: String,
    #[serde(rename = "createdAt")]
    created_at: String,
}

impl From<NewsCreatedEvent> for News {
    fn from(event: NewsCreatedEvent) -> Self {
        News {
            name: event.name,
            source: event.source,
            date: event.date,
            tags: event.tags,
            city: event.city,
            country: event.country,
        }
    }
}

async fn start_news_created_consumer<R>(
    repository: R,
    rabbitmq_url: String,
    queue_name: String,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>>
where
    R: NewsRepository + Clone + Send + Sync + 'static,
{
    let connection = Connection::connect(
        &rabbitmq_url,
        ConnectionProperties::default().with_tokio(),
    )
    .await?;

    let channel = connection.create_channel().await?;

    channel
        .queue_declare(
            &queue_name,
            QueueDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    let mut consumer = channel
        .basic_consume(
            &queue_name,
            "mi8-news-created-consumer",
            BasicConsumeOptions::default(),
            FieldTable::default(),
        )
        .await?;

    println!(
        "MI8 consumer subscribed to RabbitMQ queue '{}' at {}",
        queue_name, rabbitmq_url
    );

    tokio::spawn(async move {
        while let Some(delivery_result) = consumer.next().await {
            match delivery_result {
                Ok(delivery) => {
                    let parse_result = serde_json::from_slice::<NewsCreatedEvent>(&delivery.data);

                    match parse_result {
                        Ok(event) => {
                            let news: News = event.into();
                            match repository.create_news(news) {
                                Ok(_) => {
                                    if let Err(e) = delivery.ack(BasicAckOptions::default()).await {
                                        eprintln!("Failed to ACK message: {}", e);
                                    }
                                }
                                Err(e) => {
                                    eprintln!("Failed to persist consumed news event: {}", e);
                                    if let Err(err) = delivery
                                        .nack(BasicNackOptions {
                                            requeue: true,
                                            ..Default::default()
                                        })
                                        .await
                                    {
                                        eprintln!("Failed to NACK message: {}", err);
                                    }
                                }
                            }
                        }
                        Err(e) => {
                            eprintln!("Invalid news.created payload (dropping message): {}", e);
                            if let Err(err) = delivery.ack(BasicAckOptions::default()).await {
                                eprintln!("Failed to ACK invalid message: {}", err);
                            }
                        }
                    }
                }
                Err(e) => {
                    eprintln!("Consumer error on queue stream: {}", e);
                }
            }
        }
    });

    Ok(())
}

async fn start_offer_created_consumer<R>(
    repository: R,
    rabbitmq_url: String,
    queue_name: String,
    exchange_name: String,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>>
where
    R: NewsRepository + Clone + Send + Sync + 'static,
{
    let connection = Connection::connect(
        &rabbitmq_url,
        ConnectionProperties::default().with_tokio(),
    )
    .await?;

    let channel = connection.create_channel().await?;

    channel
        .exchange_declare(
            &exchange_name,
            ExchangeKind::Fanout,
            ExchangeDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    channel
        .queue_declare(
            &queue_name,
            QueueDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    channel
        .queue_bind(
            &queue_name,
            &exchange_name,
            "",
            QueueBindOptions::default(),
            FieldTable::default(),
        )
        .await?;

    let mut consumer = channel
        .basic_consume(
            &queue_name,
            "mi8-offer-created-consumer",
            BasicConsumeOptions::default(),
            FieldTable::default(),
        )
        .await?;

    println!(
        "MI8 consumer subscribed to RabbitMQ queue '{}' at {}",
        queue_name, rabbitmq_url
    );

    tokio::spawn(async move {
        while let Some(delivery_result) = consumer.next().await {
            match delivery_result {
                Ok(delivery) => {
                    let parse_result = serde_json::from_slice::<OfferCreatedEvent>(&delivery.data);

                    match parse_result {
                        Ok(event) => {
                            // Fields are logged for observability and validation
                            println!(
                                "MI8 received offer.created: id={}, title='{}', city='{}', domain='{}'",
                                event.offer_id, event.title, event.city, event.domain
                            );

                            match repository.increment_city_offer_stats(
                                &event.city,
                                &event.domain,
                                &event.created_at,
                            ) {
                                Ok(_) => {
                                    if let Err(e) = delivery.ack(BasicAckOptions::default()).await {
                                        eprintln!("Failed to ACK message: {}", e);
                                    }
                                }
                                Err(e) => {
                                    eprintln!("Failed to persist offer.created stats: {}", e);
                                    if let Err(err) = delivery
                                        .nack(BasicNackOptions {
                                            requeue: true,
                                            ..Default::default()
                                        })
                                        .await
                                    {
                                        eprintln!("Failed to NACK message: {}", err);
                                    }
                                }
                            }
                        }
                        Err(e) => {
                            eprintln!("Invalid offer.created payload (dropping message): {}", e);
                            if let Err(err) = delivery.ack(BasicAckOptions::default()).await {
                                eprintln!("Failed to ACK invalid message: {}", err);
                            }
                        }
                    }
                }
                Err(e) => {
                    eprintln!("Consumer error on queue stream: {}", e);
                }
            }
        }
    });

    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Get port from environment or use default
    let port = env::var("PORT").unwrap_or_else(|_| "50051".to_string());
    let addr = format!("0.0.0.0:{}", port).parse()?;

    println!("MI8 gRPC Server starting on {}", addr);

    // Get Redis URL from environment
    let redis_url = env::var("REDIS_URL").unwrap_or_else(|_| "redis://127.0.0.1:6379".to_string());
    let rabbitmq_url =
        env::var("RABBITMQ_URL").unwrap_or_else(|_| "amqp://guest:guest@127.0.0.1:5672".to_string());
    let news_created_queue =
        env::var("NEWS_CREATED_QUEUE").unwrap_or_else(|_| "news.created".to_string());
    let offer_created_queue =
        env::var("OFFER_CREATED_QUEUE").unwrap_or_else(|_| "offer.created".to_string());
    let offer_created_exchange =
        env::var("OFFER_CREATED_EXCHANGE").unwrap_or_else(|_| "offer.created".to_string());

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
            {
                let repo_for_news = repo.clone();
                let rabbit_for_news = rabbitmq_url.clone();
                let queue_for_news = news_created_queue.clone();
                tokio::spawn(async move {
                    loop {
                        match start_news_created_consumer(
                            repo_for_news.clone(),
                            rabbit_for_news.clone(),
                            queue_for_news.clone(),
                        )
                        .await
                        {
                            Ok(_) => break,
                            Err(e) => {
                                eprintln!(
                                    "Warning: failed to start news.created consumer: {}. Retrying in 3s...",
                                    e
                                );
                                sleep(Duration::from_secs(3)).await;
                            }
                        }
                    }
                });
            }

            {
                let repo_for_offer = repo.clone();
                let rabbit_for_offer = rabbitmq_url.clone();
                let queue_for_offer = offer_created_queue.clone();
                let exchange_for_offer = offer_created_exchange.clone();
                tokio::spawn(async move {
                    loop {
                        match start_offer_created_consumer(
                            repo_for_offer.clone(),
                            rabbit_for_offer.clone(),
                            queue_for_offer.clone(),
                            exchange_for_offer.clone(),
                        )
                        .await
                        {
                            Ok(_) => break,
                            Err(e) => {
                                eprintln!(
                                    "Warning: failed to start offer.created consumer: {}. Retrying in 3s...",
                                    e
                                );
                                sleep(Duration::from_secs(3)).await;
                            }
                        }
                    }
                });
            }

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

            {
                let repo_for_news = repo.clone();
                let rabbit_for_news = rabbitmq_url.clone();
                let queue_for_news = news_created_queue.clone();
                tokio::spawn(async move {
                    loop {
                        match start_news_created_consumer(
                            repo_for_news.clone(),
                            rabbit_for_news.clone(),
                            queue_for_news.clone(),
                        )
                        .await
                        {
                            Ok(_) => break,
                            Err(e) => {
                                eprintln!(
                                    "Warning: failed to start news.created consumer: {}. Retrying in 3s...",
                                    e
                                );
                                sleep(Duration::from_secs(3)).await;
                            }
                        }
                    }
                });
            }

            {
                let repo_for_offer = repo.clone();
                let rabbit_for_offer = rabbitmq_url.clone();
                let queue_for_offer = offer_created_queue.clone();
                let exchange_for_offer = offer_created_exchange.clone();
                tokio::spawn(async move {
                    loop {
                        match start_offer_created_consumer(
                            repo_for_offer.clone(),
                            rabbit_for_offer.clone(),
                            queue_for_offer.clone(),
                            exchange_for_offer.clone(),
                        )
                        .await
                        {
                            Ok(_) => break,
                            Err(e) => {
                                eprintln!(
                                    "Warning: failed to start offer.created consumer: {}. Retrying in 3s...",
                                    e
                                );
                                sleep(Duration::from_secs(3)).await;
                            }
                        }
                    }
                });
            }
            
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
