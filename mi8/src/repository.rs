use crate::proto::news::News;
use std::sync::{Arc, Mutex};

/// Repository trait for News operations
pub trait NewsRepository: Send + Sync {
    fn get_latest_news(&self, limit: usize) -> Vec<News>;
    fn get_latest_news_in_city(&self, city: &str, limit: usize) -> Vec<News>;
    fn create_news(&self, news: News) -> Result<(), String>;
}

/// In-memory array-based implementation of NewsRepository
pub struct ArrayNewsRepository {
    news: Arc<Mutex<Vec<News>>>,
}

impl ArrayNewsRepository {
    pub fn new() -> Self {
        // Hardcoded test data
        let news = vec![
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
            News {
                name: "Paris Metro Maintenance Update".to_string(),
                source: "Le Parisien".to_string(),
                date: "2026-02-19T08:00:00Z".to_string(),
                tags: vec!["transport".to_string(), "infrastructure".to_string()],
                city: "Paris".to_string(),
                country: "France".to_string(),
            },
            News {
                name: "Tokyo Innovation Summit Announced".to_string(),
                source: "Nikkei Asia".to_string(),
                date: "2026-02-18T22:00:00Z".to_string(),
                tags: vec!["technology".to_string(), "AI".to_string(), "sustainability".to_string(), "conference".to_string()],
                city: "Tokyo".to_string(),
                country: "Japan".to_string(),
            },
            News {
                name: "London Transport Strike Planned".to_string(),
                source: "The Guardian".to_string(),
                date: "2026-02-18T18:00:00Z".to_string(),
                tags: vec!["transport".to_string(), "labor".to_string(), "strike".to_string()],
                city: "London".to_string(),
                country: "United Kingdom".to_string(),
            },
            News {
                name: "New York Green Initiative Launch".to_string(),
                source: "New York Times".to_string(),
                date: "2026-02-18T15:00:00Z".to_string(),
                tags: vec!["environment".to_string(), "green-energy".to_string(), "climate".to_string()],
                city: "New York".to_string(),
                country: "United States".to_string(),
            },
            News {
                name: "Berlin Startup Funding Reaches Record High".to_string(),
                source: "TechCrunch Europe".to_string(),
                date: "2026-02-18T12:00:00Z".to_string(),
                tags: vec!["startups".to_string(), "funding".to_string(), "investment".to_string()],
                city: "Berlin".to_string(),
                country: "Germany".to_string(),
            },
        ];

        ArrayNewsRepository { 
            news: Arc::new(Mutex::new(news))
        }
    }
}

impl NewsRepository for ArrayNewsRepository {
    fn get_latest_news(&self, limit: usize) -> Vec<News> {
        // Return the latest news up to the limit
        // Already sorted by date (descending)
        let news = self.news.lock().unwrap();
        news.iter().take(limit).cloned().collect()
    }

    fn get_latest_news_in_city(&self, city: &str, limit: usize) -> Vec<News> {
        // Filter by city and return up to limit
        let news = self.news.lock().unwrap();
        news.iter()
            .filter(|n| n.city.eq_ignore_ascii_case(city))
            .take(limit)
            .cloned()
            .collect()
    }

    fn create_news(&self, news_item: News) -> Result<(), String> {
        let mut news = self.news.lock().map_err(|e| format!("Failed to acquire lock: {}", e))?;
        
        // Insert at the beginning to maintain "latest first" order
        news.insert(0, news_item);
        
        Ok(())
    }
}
