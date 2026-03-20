use crate::proto::news::{CityScore, CityStats, News};
use redis::AsyncCommands;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::sync::{Arc, Mutex};

#[derive(Serialize, Deserialize, Clone)]
struct NewsData {
    name: String,
    source: String,
    date: String,
    tags: Vec<String>,
    city: String,
    country: String,
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct CityScoreData {
    pub city: String,
    pub country: String,
    pub safety: i32,
    pub economy: i32,
    pub quality_of_life: i32,
    pub culture: i32,
    pub last_updated: String,
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct CityStatsData {
    pub city: String,
    pub total_offers: i32,
    pub offers_by_domain: HashMap<String, i32>,
    pub last_offer_date: String,
}

impl From<CityScoreData> for CityScore {
    fn from(data: CityScoreData) -> Self {
        CityScore {
            city: data.city,
            country: data.country,
            safety: data.safety,
            economy: data.economy,
            quality_of_life: data.quality_of_life,
            culture: data.culture,
            last_updated: data.last_updated,
        }
    }
}

impl From<CityStatsData> for CityStats {
    fn from(data: CityStatsData) -> Self {
        CityStats {
            city: data.city,
            total_offers: data.total_offers,
            offers_by_domain: data.offers_by_domain,
            last_offer_date: data.last_offer_date,
        }
    }
}

impl From<News> for NewsData {
    fn from(news: News) -> Self {
        NewsData {
            name: news.name,
            source: news.source,
            date: news.date,
            tags: news.tags,
            city: news.city,
            country: news.country,
        }
    }
}

impl From<NewsData> for News {
    fn from(data: NewsData) -> Self {
        News {
            name: data.name,
            source: data.source,
            date: data.date,
            tags: data.tags,
            city: data.city,
            country: data.country,
        }
    }
}

/// Repository trait for News operations
pub trait NewsRepository: Send + Sync {
    fn get_latest_news(&self, limit: usize) -> Vec<News>;
    fn get_latest_news_in_city(&self, city: &str, limit: usize) -> Vec<News>;
    fn create_news(&self, news: News) -> Result<(), String>;
    fn get_city_score(&self, city: &str) -> Option<CityScore>;
    fn get_top_cities(&self, limit: usize) -> Vec<CityScore>;
    fn increment_city_offer_stats(&self, city: &str, domain: &str, offer_date: &str) -> Result<(), String>;
    fn get_city_stats(&self, city: &str) -> Option<CityStats>;
}

/// Calculate score impact from news tags
fn calculate_score_impact(tags: &[String]) -> (i32, i32, i32, i32) {
    let mut safety = 0;
    let mut economy = 0;
    let mut quality_of_life = 0;
    let mut culture = 0;

    for tag in tags {
        let tag_lower = tag.to_lowercase();
        match tag_lower.as_str() {
            "innovation" => {
                safety += 20;
                economy += 60;
                quality_of_life += 30;
                culture += 5;
            }
            "culture" => {
                economy += 15;
                quality_of_life += 40;
                culture += 75;
            }
            "healthcare" => {
                safety += 30;
                economy += 20;
                quality_of_life += 30;
            }
            "entertainment" => {
                quality_of_life += 20;
                economy += 25;
                culture += 35;
            }
            "crisis" => {
                safety -= 80;
                economy -= 100;
                quality_of_life -= 60;
                culture -= 30;
            }
            "crime" => {
                safety -= 120;
                economy -= 50;
                quality_of_life -= 80;
                culture -= 40;
            }
            "disaster" => {
                safety -= 100;
                economy -= 70;
                quality_of_life -= 90;
                culture -= 30;
            }
            _ => {} // Unknown tags don't affect scores
        }
    }

    (safety, economy, quality_of_life, culture)
}

/// In-memory array-based implementation of NewsRepository
#[derive(Clone)]
pub struct ArrayNewsRepository {
    news: Arc<Mutex<Vec<News>>>,
    city_scores: Arc<Mutex<HashMap<String, CityScoreData>>>,
    city_stats: Arc<Mutex<HashMap<String, CityStatsData>>>,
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
            news: Arc::new(Mutex::new(news)),
            city_scores: Arc::new(Mutex::new(HashMap::new())),
            city_stats: Arc::new(Mutex::new(HashMap::new())),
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
        
        // Calculate score impact
        let (safety, economy, quality_of_life, culture) = calculate_score_impact(&news_item.tags);
        
        // Update city scores
        let mut scores = self.city_scores.lock().map_err(|e| format!("Failed to acquire lock: {}", e))?;
        let city_key = news_item.city.to_lowercase();
        
        let score = scores.entry(city_key).or_insert(CityScoreData {
            city: news_item.city.clone(),
            country: news_item.country.clone(),
            safety: 1000,
            economy: 1000,
            quality_of_life: 1000,
            culture: 1000,
            last_updated: chrono::Utc::now().to_rfc3339(),
        });
        
        // Update scores (cannot go below 0)
        score.safety = (score.safety + safety).max(0);
        score.economy = (score.economy + economy).max(0);
        score.quality_of_life = (score.quality_of_life + quality_of_life).max(0);
        score.culture = (score.culture + culture).max(0);
        score.last_updated = chrono::Utc::now().to_rfc3339();
        
        // Insert at the beginning to maintain "latest first" order
        news.insert(0, news_item);
        
        Ok(())
    }
    
    fn get_city_score(&self, city: &str) -> Option<CityScore> {
        let scores = self.city_scores.lock().unwrap();
        let city_key = city.to_lowercase();
        scores.get(&city_key).map(|s| s.clone().into())
    }
    
    fn get_top_cities(&self, limit: usize) -> Vec<CityScore> {
        let scores = self.city_scores.lock().unwrap();
        let mut cities: Vec<CityScoreData> = scores.values().cloned().collect();
        
        // Sort by total score (sum of all categories) descending
        cities.sort_by(|a, b| {
            let total_a = a.safety + a.economy + a.quality_of_life + a.culture;
            let total_b = b.safety + b.economy + b.quality_of_life + b.culture;
            total_b.cmp(&total_a)
        });
        
        cities.into_iter().take(limit).map(|s| s.into()).collect()
    }

    fn increment_city_offer_stats(&self, city: &str, domain: &str, offer_date: &str) -> Result<(), String> {
        let mut stats = self
            .city_stats
            .lock()
            .map_err(|e| format!("Failed to acquire lock: {}", e))?;

        let city_key = city.to_lowercase();
        let entry = stats.entry(city_key).or_insert(CityStatsData {
            city: city.to_string(),
            total_offers: 0,
            offers_by_domain: HashMap::new(),
            last_offer_date: offer_date.to_string(),
        });

        entry.total_offers += 1;
        let domain_key = domain.to_lowercase();
        *entry.offers_by_domain.entry(domain_key).or_insert(0) += 1;
        entry.last_offer_date = offer_date.to_string();

        Ok(())
    }

    fn get_city_stats(&self, city: &str) -> Option<CityStats> {
        let stats = self.city_stats.lock().ok()?;
        let city_key = city.to_lowercase();
        stats.get(&city_key).cloned().map(|s| s.into())
    }
}

/// Redis-based implementation of NewsRepository using sorted sets
#[derive(Clone)]
pub struct RedisNewsRepository {
    client: redis::Client,
}

impl RedisNewsRepository {
    pub fn new(redis_url: &str) -> Result<Self, redis::RedisError> {
        let client = redis::Client::open(redis_url)?;
        Ok(RedisNewsRepository { client })
    }

    async fn get_connection(&self) -> Result<redis::aio::MultiplexedConnection, redis::RedisError> {
        self.client.get_multiplexed_tokio_connection().await
    }

    // Helper to parse timestamp for scoring (higher score = more recent)
    fn parse_timestamp(date_str: &str) -> i64 {
        // Parse ISO 8601 timestamp and convert to Unix timestamp
        // For simplicity, we'll use the string directly as a sortable key
        // In production, parse properly with chrono
        chrono::DateTime::parse_from_rfc3339(date_str)
            .map(|dt| dt.timestamp())
            .unwrap_or(0)
    }
}

impl NewsRepository for RedisNewsRepository {
    fn get_latest_news(&self, limit: usize) -> Vec<News> {
        // Use tokio block_in_place to run async code in sync context
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = match self.get_connection().await {
                    Ok(c) => c,
                    Err(_) => return Vec::new(),
                };

                // Get news from sorted set (highest scores first = most recent)
                let news_ids: Vec<String> = match conn
                    .zrevrange("news:all", 0, (limit - 1) as isize)
                    .await
                {
                    Ok(ids) => ids,
                    Err(_) => return Vec::new(),
                };

                let mut result = Vec::new();
                for news_id in news_ids {
                    if let Ok(Some(json_str)) = conn.get::<_, Option<String>>(&news_id).await {
                        if let Ok(news_data) = serde_json::from_str::<NewsData>(&json_str) {
                            result.push(news_data.into());
                        }
                    }
                }

                result
            })
        })
    }

    fn get_latest_news_in_city(&self, city: &str, limit: usize) -> Vec<News> {
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = match self.get_connection().await {
                    Ok(c) => c,
                    Err(_) => return Vec::new(),
                };

                let city_key = format!("news:city:{}", city.to_lowercase());

                // Get news from city-specific sorted set
                let news_ids: Vec<String> = match conn
                    .zrevrange(&city_key, 0, (limit - 1) as isize)
                    .await
                {
                    Ok(ids) => ids,
                    Err(_) => return Vec::new(),
                };

                let mut result = Vec::new();
                for news_id in news_ids {
                    if let Ok(Some(json_str)) = conn.get::<_, Option<String>>(&news_id).await {
                        if let Ok(news_data) = serde_json::from_str::<NewsData>(&json_str) {
                            result.push(news_data.into());
                        }
                    }
                }

                result
            })
        })
    }

    fn create_news(&self, news_item: News) -> Result<(), String> {
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = self
                    .get_connection()
                    .await
                    .map_err(|e| format!("Redis connection failed: {}", e))?;

                // Generate unique ID for the news item
                let news_id = format!("news:{}", uuid::Uuid::new_v4());
                let score = Self::parse_timestamp(&news_item.date);

                // Convert to NewsData for serialization
                let news_data: NewsData = news_item.clone().into();
                let json_str = serde_json::to_string(&news_data)
                    .map_err(|e| format!("Failed to serialize news: {}", e))?;

                // Store the news item
                conn.set::<_, _, ()>(&news_id, json_str)
                    .await
                    .map_err(|e| format!("Failed to store news: {}", e))?;

                // Add to global sorted set
                conn.zadd::<_, _, _, ()>("news:all", &news_id, score)
                    .await
                    .map_err(|e| format!("Failed to add to global index: {}", e))?;

                // Add to city-specific sorted set
                let city_key = format!("news:city:{}", news_item.city.to_lowercase());
                conn.zadd::<_, _, _, ()>(&city_key, &news_id, score)
                    .await
                    .map_err(|e| format!("Failed to add to city index: {}", e))?;

                // Update city scores
                let (safety, economy, quality_of_life, culture) = calculate_score_impact(&news_item.tags);
                let score_key = format!("city_score:{}", news_item.city.to_lowercase());
                
                // Get or initialize city score
                let current_score: Option<String> = conn.get(&score_key).await.ok().flatten();
                let mut city_score = if let Some(json) = current_score {
                    serde_json::from_str::<CityScoreData>(&json).unwrap_or(CityScoreData {
                        city: news_item.city.clone(),
                        country: news_item.country.clone(),
                        safety: 1000,
                        economy: 1000,
                        quality_of_life: 1000,
                        culture: 1000,
                        last_updated: chrono::Utc::now().to_rfc3339(),
                    })
                } else {
                    CityScoreData {
                        city: news_item.city.clone(),
                        country: news_item.country.clone(),
                        safety: 1000,
                        economy: 1000,
                        quality_of_life: 1000,
                        culture: 1000,
                        last_updated: chrono::Utc::now().to_rfc3339(),
                    }
                };
                
                // Update scores (cannot go below 0)
                city_score.safety = (city_score.safety + safety).max(0);
                city_score.economy = (city_score.economy + economy).max(0);
                city_score.quality_of_life = (city_score.quality_of_life + quality_of_life).max(0);
                city_score.culture = (city_score.culture + culture).max(0);
                city_score.last_updated = chrono::Utc::now().to_rfc3339();
                
                // Store updated score
                let score_json = serde_json::to_string(&city_score)
                    .map_err(|e| format!("Failed to serialize city score: {}", e))?;
                conn.set::<_, _, ()>(&score_key, score_json)
                    .await
                    .map_err(|e| format!("Failed to store city score: {}", e))?;
                
                // Add to total score sorted set for top cities ranking
                let total_score = city_score.safety + city_score.economy + city_score.quality_of_life + city_score.culture;
                conn.zadd::<_, _, _, ()>("city_scores:total", &score_key, total_score as f64)
                    .await
                    .map_err(|e| format!("Failed to add to city rankings: {}", e))?;

                Ok(())
            })
        })
    }
    
    fn get_city_score(&self, city: &str) -> Option<CityScore> {
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = match self.get_connection().await {
                    Ok(c) => c,
                    Err(_) => return None,
                };
                
                let score_key = format!("city_score:{}", city.to_lowercase());
                let score_json: Option<String> = conn.get(&score_key).await.ok().flatten();
                
                score_json.and_then(|json| {
                    serde_json::from_str::<CityScoreData>(&json)
                        .ok()
                        .map(|data| data.into())
                })
            })
        })
    }
    
    fn get_top_cities(&self, limit: usize) -> Vec<CityScore> {
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = match self.get_connection().await {
                    Ok(c) => c,
                    Err(_) => return Vec::new(),
                };
                
                // Get top scoring cities from sorted set (highest scores first)
                let score_keys: Vec<String> = match conn
                    .zrevrange("city_scores:total", 0, (limit - 1) as isize)
                    .await
                {
                    Ok(keys) => keys,
                    Err(_) => return Vec::new(),
                };
                
                let mut result = Vec::new();
                for key in score_keys {
                    if let Ok(Some(json_str)) = conn.get::<_, Option<String>>(&key).await {
                        if let Ok(city_data) = serde_json::from_str::<CityScoreData>(&json_str) {
                            result.push(city_data.into());
                        }
                    }
                }
                
                result
            })
        })
    }

    fn increment_city_offer_stats(&self, city: &str, domain: &str, offer_date: &str) -> Result<(), String> {
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = self
                    .get_connection()
                    .await
                    .map_err(|e| format!("Redis connection failed: {}", e))?;

                let key = format!("city_stats:{}", city.to_lowercase());
                let existing: Option<String> = conn.get(&key).await.ok().flatten();

                let mut stats = if let Some(json) = existing {
                    serde_json::from_str::<CityStatsData>(&json).unwrap_or(CityStatsData {
                        city: city.to_string(),
                        total_offers: 0,
                        offers_by_domain: HashMap::new(),
                        last_offer_date: offer_date.to_string(),
                    })
                } else {
                    CityStatsData {
                        city: city.to_string(),
                        total_offers: 0,
                        offers_by_domain: HashMap::new(),
                        last_offer_date: offer_date.to_string(),
                    }
                };

                stats.total_offers += 1;
                let domain_key = domain.to_lowercase();
                *stats.offers_by_domain.entry(domain_key).or_insert(0) += 1;
                stats.last_offer_date = offer_date.to_string();

                let json = serde_json::to_string(&stats)
                    .map_err(|e| format!("Failed to serialize city stats: {}", e))?;

                conn.set::<_, _, ()>(&key, json)
                    .await
                    .map_err(|e| format!("Failed to store city stats: {}", e))?;

                Ok(())
            })
        })
    }

    fn get_city_stats(&self, city: &str) -> Option<CityStats> {
        tokio::task::block_in_place(|| {
            tokio::runtime::Handle::current().block_on(async {
                let mut conn = match self.get_connection().await {
                    Ok(c) => c,
                    Err(_) => return None,
                };

                let key = format!("city_stats:{}", city.to_lowercase());
                let json: Option<String> = conn.get(&key).await.ok().flatten();

                json.and_then(|value| serde_json::from_str::<CityStatsData>(&value).ok())
                    .map(|data| data.into())
            })
        })
    }
}
