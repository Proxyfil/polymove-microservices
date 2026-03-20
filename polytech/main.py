from fastapi import FastAPI, HTTPException
import psycopg2
import os
import httpx
import asyncio
import json
import pika
import aio_pika
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from dto import student as student_dto
from dto import internship as internship_dto
from dto import news as news_dto
from models import student
from clients.mi8_client import MI8Client
from typing import Optional

global connection
global mi8_client
global offer_created_consumer_task

# Initialize global MI8 client (will be connected at startup)
mi8_client = None
offer_created_consumer_task = None

def init_db(connection):
    """Initialize the database connection and create tables if they don't exist"""
    cursor = connection.cursor()
    
    # Create students table
    cursor.execute("""CREATE TABLE IF NOT EXISTS students (
        id SERIAL PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        firstname VARCHAR(255) NOT NULL,
        domain VARCHAR(255) NOT NULL
    )""")
    
    # Create internships table
    cursor.execute("""CREATE TABLE IF NOT EXISTS internships (
        id SERIAL PRIMARY KEY,
        student_id INTEGER NOT NULL,
        offer_id VARCHAR(255) NOT NULL,
        status VARCHAR(50) NOT NULL,
        message TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
    )""")

    # Create notifications table
    cursor.execute("""CREATE TABLE IF NOT EXISTS notifications (
        id SERIAL PRIMARY KEY,
        student_id INTEGER NOT NULL,
        type VARCHAR(50) NOT NULL,
        offer_id VARCHAR(255) NOT NULL,
        message TEXT NOT NULL,
        is_read BOOLEAN NOT NULL DEFAULT FALSE,
        created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
    )""")
    
    connection.commit()

try:
    connection = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        database=os.getenv("POSTGRES_DB", "polytech"),
        user=os.getenv("POSTGRES_USER", "polytech"),
        password=os.getenv("POSTGRES_PASSWORD", "password"),
        port=os.getenv("POSTGRES_PORT", "5432")
    )
    print("Connected to PostgreSQL successfully!")

    init_db(connection)
except Exception as e:
    print("Error connecting to PostgreSQL:", e)


app = FastAPI(title="Polytech API", version="1.0.0")


def publish_student_registered_event(student_id: int, firstname: str, name: str, domain: str):
    """Publish student.registered event to RabbitMQ queue."""
    rabbitmq_url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672")
    queue_name = os.getenv("STUDENT_REGISTERED_QUEUE", "student.registered")

    full_name = f"{(firstname or '').strip()} {(name or '').strip()}".strip()
    event_payload = {
        "studentId": student_id,
        "name": full_name,
        "domain": domain,
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }

    parameters = pika.URLParameters(rabbitmq_url)
    connection = pika.BlockingConnection(parameters)
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)
    channel.basic_publish(
        exchange="",
        routing_key=queue_name,
        body=json.dumps(event_payload),
        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
    )
    connection.close()


async def consume_offer_created_events():
    """Consume offer.created events and create notifications for matching students."""
    rabbitmq_url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672")
    queue_name = os.getenv("OFFER_CREATED_QUEUE", "offer.created.polytech")
    exchange_name = os.getenv("OFFER_CREATED_EXCHANGE", "offer.created")

    while True:
        try:
            amqp_connection = await aio_pika.connect_robust(rabbitmq_url)
            channel = await amqp_connection.channel()
            await channel.set_qos(prefetch_count=20)
            exchange = await channel.declare_exchange(
                exchange_name,
                aio_pika.ExchangeType.FANOUT,
                durable=True,
            )
            queue = await channel.declare_queue(queue_name, durable=True)
            await queue.bind(exchange)

            print(
                f"Polytech consumer subscribed to exchange '{exchange_name}' "
                f"via queue '{queue_name}' at {rabbitmq_url}"
            )

            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process(requeue=False):
                        try:
                            payload = json.loads(message.body.decode("utf-8"))

                            offer_id = payload.get("offerId")
                            offer_title = payload.get("title") or "New offer"
                            offer_city = payload.get("city") or "Unknown city"
                            offer_domain = payload.get("domain")

                            if not offer_id or not offer_domain:
                                raise ValueError("Missing required offer.created fields")

                            cursor = connection.cursor()
                            cursor.execute(
                                "SELECT id FROM students WHERE LOWER(domain) = LOWER(%s)",
                                (offer_domain,)
                            )
                            matching_students = cursor.fetchall()

                            for student_row in matching_students:
                                student_id = student_row[0]
                                notification_message = (
                                    f"New offer available in your domain ({offer_domain}): "
                                    f"{offer_title} in {offer_city}"
                                )
                                cursor.execute(
                                    """
                                    INSERT INTO notifications (student_id, type, offer_id, message, is_read)
                                    VALUES (%s, %s, %s, %s, FALSE)
                                    """,
                                    (student_id, "new_offer", offer_id, notification_message)
                                )

                            connection.commit()
                        except Exception as consumer_error:
                            print(f"Invalid offer.created event ignored: {consumer_error}")
        except Exception as err:
            print(f"Polytech offer.created consumer error: {err}. Retrying in 3 seconds...")
            await asyncio.sleep(3)

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global mi8_client
    global offer_created_consumer_task
    try:
        mi8_client = MI8Client()
        mi8_client.connect()
        print("Connected to MI8 gRPC service successfully!")
    except Exception as e:
        print(f"Warning: Could not connect to MI8 service: {e}")
        mi8_client = None

    offer_created_consumer_task = asyncio.create_task(consume_offer_created_events())

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global mi8_client
    global offer_created_consumer_task
    if mi8_client:
        try:
            mi8_client.close()
            print("Closed MI8 gRPC connection")
        except:
            pass

    if offer_created_consumer_task:
        offer_created_consumer_task.cancel()
        try:
            await offer_created_consumer_task
        except asyncio.CancelledError:
            pass

# Routes
@app.get("/")
def read_root():
    """Root endpoint"""
    return {"message": "Welcome to Polytech API", "version": "1.0.0"}


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"service": "polytech", "status": "healthy"}

@app.get("/health/db")
def health_check_db():
    """Database health check endpoint"""
    return {"service": "postgresql", "status": "healthy" if connection else "unhealthy"}

@app.post("/student", status_code=201)
def create_student(student: student_dto.CreateStudentDto): 
    """Create a new student"""
    try:
        cursor = connection.cursor()
        cursor.execute("INSERT INTO students (name, firstname, domain) VALUES (%s, %s, %s) RETURNING id", (student.name, student.firstname, student.domain))
        student_id = cursor.fetchone()[0]
        connection.commit()

        try:
            publish_student_registered_event(
                student_id=student_id,
                firstname=student.firstname,
                name=student.name,
                domain=student.domain,
            )
        except Exception as publish_error:
            print(f"Warning: failed to publish student.registered event for student {student_id}: {publish_error}")

        return {"message": "Student created successfully", "student_id": student_id}
    except Exception as e: 
        return {"error": str(e)}
    
@app.get("/student/{id}")
def get_student(id: int):
    """Get a student by ID"""
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT id, name, firstname, domain FROM students WHERE id = %s", (str(id),))
        student = cursor.fetchone()
        connection.commit()
        if student:
            return {"id": student[0], "name": student[1], "firstname": student[2], "domain": student[3]}
        else:
            return {"error": "Student not found"}
    except Exception as e:
        return {"error": str(e)}

@app.put("/student/{id}")
def update_student(id: int, student: student_dto.UpdateStudentDto):
    """Update the fields of a student"""
    try:
        cursor = connection.cursor()
        
        # Build dynamic update query based on provided fields
        update_fields = []
        values = []
        
        if student.name is not None:
            update_fields.append("name = %s")
            values.append(student.name)
        
        if student.firstname is not None:
            update_fields.append("firstname = %s")
            values.append(student.firstname)
        
        if student.domain is not None:
            update_fields.append("domain = %s")
            values.append(student.domain)
        
        if not update_fields:
            return {"error": "No fields to update"}
        
        # Add id to values for WHERE clause
        values.append(id)
        
        query = f"UPDATE students SET {', '.join(update_fields)} WHERE id = %s"
        cursor.execute(query, values)
        connection.commit()
        
        if cursor.rowcount == 0:
            return {"error": "Student not found"}
        
        return {"message": "Student updated successfully", "student_id": id}
    except Exception as e:
        return {"error": str(e)}

@app.delete("/student/{id}")
def delete_student(id: int):
    """Delete a student"""
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM students WHERE id = %s", (id,))
        connection.commit()
        
        if cursor.rowcount == 0:
            return {"error": "Student not found"}
        
        return {"message": "Student deleted successfully", "student_id": id}
    except Exception as e:
        return {"error": str(e)}


# Internship endpoints
@app.post("/internship")
async def create_internship(request: internship_dto.CreateInternshipDto):
    """Register a student for an internship"""
    try:
        # 1. Validate student exists
        cursor = connection.cursor()
        cursor.execute("SELECT id, domain FROM students WHERE id = %s", (request.student_id,))
        student = cursor.fetchone()
        
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        
        student_id, student_domain = student
        
        # 2. Fetch offer from Erasmumu service
        erasmumu_url = os.getenv("ERASMUMU_URL", "http://erasmumu-service:8080")
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{erasmumu_url}/offer/{request.offer_id}")
                
                if response.status_code == 404:
                    raise HTTPException(status_code=404, detail="Offer not found")
                
                if response.status_code == 400:
                    raise HTTPException(status_code=404, detail="Offer not found")
                
                if response.status_code != 200:
                    raise HTTPException(status_code=500, detail="Failed to fetch offer from Erasmumu")
                
                offer = response.json()
            except httpx.RequestError as e:
                raise HTTPException(status_code=503, detail=f"Could not connect to Erasmumu service: {str(e)}")
        
        # 3. Validate domain match
        status = "rejected"
        message = ""
        
        if student_domain.lower() == offer.get("domain", "").lower():
            status = "approved"
            message = f"Registration approved: Student's domain ({student_domain}) matches the offer's domain ({offer.get('domain')})"
        else:
            status = "rejected"
            message = f"Registration rejected: Student's domain ({student_domain}) does not match the offer's required domain ({offer.get('domain')})"
        
        # 4. Save internship registration
        cursor.execute(
            "INSERT INTO internships (student_id, offer_id, status, message) VALUES (%s, %s, %s, %s) RETURNING id",
            (request.student_id, request.offer_id, status, message)
        )
        internship_id = cursor.fetchone()[0]
        connection.commit()
        
        return internship_dto.InternshipResponseDto(
            id=internship_id,
            student_id=request.student_id,
            offer_id=request.offer_id,
            status=status,
            message=message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/internship/{id}")
def get_internship(id: int):
    """Retrieve the status of a registration"""
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, student_id, offer_id, status, message FROM internships WHERE id = %s",
            (id,)
        )
        internship = cursor.fetchone()
        
        if not internship:
            raise HTTPException(status_code=404, detail="Internship registration not found")
        
        return internship_dto.InternshipResponseDto(
            id=internship[0],
            student_id=internship[1],
            offer_id=internship[2],
            status=internship[3],
            message=internship[4]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Personalized Recommendations
@app.get("/students/{student_id}/recommended-offers")
async def get_recommended_offers(
    student_id: int,
    limit: Optional[int] = 5,
    sort_by: Optional[str] = None
):
    """
    Get personalized offer recommendations for a student
    
    Path Parameters:
    - student_id: Student ID
    
    Query Parameters:
    - limit: Maximum number of offers to return (default: 5)
    - sort_by: Score category to sort by (safety, economy, quality_of_life, culture)
    
    Returns student profile with enriched and sorted offers
    """
    try:
        # Step 1: Retrieve student from database
        cursor = connection.cursor()
        cursor.execute("SELECT id, name, firstname, domain FROM students WHERE id = %s", (student_id,))
        student = cursor.fetchone()
        
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        
        student_data = {
            "id": student[0],
            "name": student[1],
            "firstname": student[2],
            "domain": student[3]
        }
        
        # Step 2: Fetch offers matching student's domain from Erasmumu
        erasmumu_url = os.getenv("ERASMUMU_URL", "http://erasmumu-service:8080")
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(f"{erasmumu_url}/offers", params={"domain": student_data["domain"]})
                response.raise_for_status()
                offers_data = response.json()
            except httpx.TimeoutException:
                raise HTTPException(status_code=504, detail="Erasmumu service timeout")
            except httpx.RequestError as e:
                raise HTTPException(status_code=503, detail=f"Erasmumu service unavailable: {str(e)}")
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    offers_data = []
                else:
                    raise HTTPException(status_code=e.response.status_code, detail=f"Erasmumu error: {e.response.text}")
        
        if not offers_data:
            return {
                "student": student_data,
                "offers": [],
                "count": 0
            }
        
        # Step 3: Collect unique cities for parallel MI8 enrichment
        unique_cities = set()
        for offer in offers_data:
            if offer.get("city"):
                unique_cities.add(offer["city"])
        
        # Fetch city scores and news in parallel
        city_scores = {}
        city_news = {}
        
        if unique_cities and mi8_client:
            try:
                # Define functions to fetch data
                def fetch_city_data(city):
                    try:
                        score = mi8_client.get_city_score(city)
                        news = mi8_client.get_latest_news_in_city(city, limit=3)
                        return (city, score, news)
                    except Exception as e:
                        print(f"Error fetching data for city {city}: {str(e)}")
                        return (city, None, [])
                
                # Use ThreadPoolExecutor for parallel calls
                with ThreadPoolExecutor(max_workers=min(len(unique_cities), 10)) as executor:
                    loop = asyncio.get_event_loop()
                    results = await loop.run_in_executor(
                        None,
                        lambda: list(executor.map(fetch_city_data, unique_cities))
                    )
                    
                    for city, score, news in results:
                        if score:
                            city_scores[city] = score
                        if news:
                            city_news[city] = news
                    
            except Exception as e:
                print(f"MI8 service error: {str(e)}")
        
        # Step 4: Enrich offers with MI8 data
        enriched_offers = []
        for offer in offers_data:
            city = offer.get("city")
            enriched_offer = {
                "id": offer.get("id"),
                "title": offer.get("title"),
                "link": offer.get("link"),
                "city": city,
                "domain": offer.get("domain"),
                "salary": offer.get("salary"),
                "startDate": offer.get("startDate"),
                "endDate": offer.get("endDate"),
                "available": offer.get("available"),
                "cityScore": city_scores.get(city),
                "cityNews": city_news.get(city, [])
            }
            enriched_offers.append(enriched_offer)
        
        # Step 5: Sort offers if sort_by parameter is provided
        if sort_by:
            valid_sort_fields = ["safety", "economy", "quality_of_life", "culture"]
            if sort_by not in valid_sort_fields:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid sort_by parameter. Must be one of: {', '.join(valid_sort_fields)}"
                )
            
            # Sort by the specified score (descending), offers without scores go last
            enriched_offers.sort(
                key=lambda x: x.get("cityScore", {}).get(sort_by, -1) if x.get("cityScore") else -1,
                reverse=True
            )
        
        # Step 6: Limit results
        limited_offers = enriched_offers[:limit]
        
        return {
            "student": student_data,
            "offers": limited_offers,
            "count": len(limited_offers)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/students/{student_id}/notifications")
def get_student_notifications(student_id: int):
    """Get all notifications for a student."""
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM students WHERE id = %s", (student_id,))
        existing_student = cursor.fetchone()

        if not existing_student:
            raise HTTPException(status_code=404, detail="Student not found")

        cursor.execute(
            """
            SELECT id, student_id, type, offer_id, message, is_read, created_at
            FROM notifications
            WHERE student_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            (student_id,)
        )
        notifications = cursor.fetchall()

        data = []
        for n in notifications:
            data.append({
                "id": n[0],
                "studentId": n[1],
                "type": n[2],
                "offerId": n[3],
                "message": n[4],
                "read": n[5],
                "createdAt": n[6].isoformat() if n[6] else None,
            })

        return {"notifications": data, "count": len(data)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/notifications/{notification_id}/read")
def mark_notification_as_read(notification_id: int):
    """Mark one notification as read."""
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE notifications SET is_read = TRUE WHERE id = %s",
            (notification_id,)
        )
        connection.commit()

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Notification not found")

        return {"message": "Notification marked as read", "notificationId": notification_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# API Gateway / Aggregation endpoints
@app.get("/offer")
async def get_aggregated_offers(
    limit: Optional[int] = 10,
    city: Optional[str] = None,
    domain: Optional[str] = None
):
    """
    API Gateway endpoint - Aggregates offers from Erasmumu with city scores from MI8
    
    Query Parameters:
    - limit: Maximum number of offers to return (default: 10)
    - city: Filter offers by city
    - domain: Filter offers by domain
    
    Returns enriched offers with city scores
    """
    erasmumu_url = os.getenv("ERASMUMU_URL", "http://erasmumu-service:8080")
    
    try:
        # Step 1: Fetch offers from Erasmumu service
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Build query parameters for Erasmumu
            params = {}
            if city:
                params['city'] = city
            if domain:
                params['domain'] = domain
            
            try:
                response = await client.get(f"{erasmumu_url}/offers", params=params)
                response.raise_for_status()
                offers_data = response.json()
            except httpx.TimeoutException:
                raise HTTPException(status_code=504, detail="Erasmumu service timeout")
            except httpx.RequestError as e:
                raise HTTPException(status_code=503, detail=f"Erasmumu service unavailable: {str(e)}")
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    offers_data = []
                else:
                    raise HTTPException(status_code=e.response.status_code, detail=f"Erasmumu error: {e.response.text}")
        
        # Handle empty offers list
        if not offers_data or (isinstance(offers_data, list) and len(offers_data) == 0):
            return {"offers": [], "count": 0}
        
        # Limit the offers first
        limited_offers = offers_data[:limit]
        
        # Step 2: Collect unique cities from offers
        unique_cities = set()
        for offer in limited_offers:
            if offer.get("city"):
                unique_cities.add(offer["city"])
        
        # Step 3: Fetch city scores in parallel
        city_scores = {}
        if unique_cities and mi8_client:
            try:
                # Define function to fetch city score using the global client
                def fetch_city_score(city):
                    try:
                        return (city, mi8_client.get_city_score(city))
                    except Exception as e:
                        print(f"No score available for city {city}: {str(e)}")
                        return (city, None)
                
                # Use ThreadPoolExecutor to make parallel calls
                with ThreadPoolExecutor(max_workers=min(len(unique_cities), 10)) as executor:
                    # Run all city score requests in parallel
                    loop = asyncio.get_event_loop()
                    results = await loop.run_in_executor(
                        None,
                        lambda: list(executor.map(fetch_city_score, unique_cities))
                    )
                    
                    # Build city scores dictionary
                    for city, score in results:
                        if score:
                            city_scores[city] = score
                    
            except Exception as e:
                print(f"MI8 service error: {str(e)}")
        
        # Step 4: Assemble final response with cached city scores
        enriched_offers = []
        for offer in limited_offers:
            enriched_offer = {
                "id": offer.get("id"),
                "title": offer.get("title"),
                "link": offer.get("link"),
                "city": offer.get("city"),
                "domain": offer.get("domain"),
                "salary": offer.get("salary"),
                "startDate": offer.get("startDate"),
                "endDate": offer.get("endDate"),
                "available": offer.get("available"),
                "cityScore": city_scores.get(offer.get("city"))
            }
            enriched_offers.append(enriched_offer)
        
        return {
            "offers": enriched_offers,
            "count": len(enriched_offers)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# MI8 News endpoints
@app.get("/news")
def get_latest_news(limit: int = 10):
    """Get latest news from MI8 service"""
    if not mi8_client:
        raise HTTPException(status_code=503, detail="MI8 service is not available")
    
    try:
        news = mi8_client.get_latest_news(limit=limit)
        return {"news": news, "count": len(news)}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.get("/news/city/{city}")
def get_news_by_city(city: str, limit: int = 10):
    """Get latest news for a specific city from MI8 service"""
    if not mi8_client:
        raise HTTPException(status_code=503, detail="MI8 service is not available")
    
    try:
        news = mi8_client.get_latest_news_in_city(city=city, limit=limit)
        return {"city": city, "news": news, "count": len(news)}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.post("/news")
def create_news(news: news_dto.CreateNewsDto):
    """Create a new news item in MI8 service"""
    if not mi8_client:
        raise HTTPException(status_code=503, detail="MI8 service is not available")
    
    try:
        result = mi8_client.create_news(
            name=news.name,
            source=news.source,
            date=news.date,
            tags=news.tags,
            city=news.city,
            country=news.country
        )
        return result
    except Exception as e:
        error_msg = str(e)
        # Handle gRPC INVALID_ARGUMENT errors as 400 Bad Request
        if "INVALID_ARGUMENT" in error_msg or "cannot be empty" in error_msg:
            raise HTTPException(status_code=400, detail=f"Invalid request: {error_msg}")
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {error_msg}")


@app.get("/city-score/{city}")
def get_city_score(city: str):
    """Get the score for a specific city from MI8 service"""
    if not mi8_client:
        raise HTTPException(status_code=503, detail="MI8 service is not available")
    
    try:
        score = mi8_client.get_city_score(city=city)
        if score is None:
            raise HTTPException(status_code=404, detail=f"No score found for city: {city}")
        return score
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.get("/top-cities")
def get_top_cities(limit: int = 10):
    """Get the top cities by score from MI8 service"""
    if not mi8_client:
        raise HTTPException(status_code=503, detail="MI8 service is not available")
    
    try:
        cities = mi8_client.get_top_cities(limit=limit)
        return {"cities": cities, "count": len(cities)}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.get("/city-stats/{city}")
def get_city_stats(city: str):
    """Get offer-related city stats from MI8 service."""
    if not mi8_client:
        raise HTTPException(status_code=503, detail="MI8 service is not available")

    try:
        stats = mi8_client.get_city_stats(city=city)
        if stats is None:
            raise HTTPException(status_code=404, detail=f"No city stats found for city: {city}")
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
