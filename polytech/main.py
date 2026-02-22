from fastapi import FastAPI, HTTPException
import psycopg2
import os
import httpx
from dto import student as student_dto
from dto import internship as internship_dto
from dto import news as news_dto
from models import student
from clients.mi8_client import MI8Client

global connection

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

@app.post("/student")
def create_student(student: student_dto.CreateStudentDto): 
    """Create a new student"""
    try:
        cursor = connection.cursor()
        cursor.execute("INSERT INTO students (name, firstname, domain) VALUES (%s, %s, %s) RETURNING id", (student.name, student.firstname, student.domain))
        student_id = cursor.fetchone()[0]
        connection.commit()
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


# MI8 News endpoints
@app.get("/news")
def get_latest_news(limit: int = 10):
    """Get latest news from MI8 service"""
    try:
        with MI8Client() as client:
            news = client.get_latest_news(limit=limit)
            return {"news": news, "count": len(news)}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.get("/news/city/{city}")
def get_news_by_city(city: str, limit: int = 10):
    """Get latest news for a specific city from MI8 service"""
    try:
        with MI8Client() as client:
            news = client.get_latest_news_in_city(city=city, limit=limit)
            return {"city": city, "news": news, "count": len(news)}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.post("/news")
def create_news(news: news_dto.CreateNewsDto):
    """Create a new news item in MI8 service"""
    try:
        with MI8Client() as client:
            result = client.create_news(
                name=news.name,
                source=news.source,
                date=news.date,
                tags=news.tags,
                city=news.city,
                country=news.country
            )
            return result
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


@app.get("/city-score/{city}")
def get_city_score(city: str):
    """Get the score for a specific city from MI8 service"""
    try:
        with MI8Client() as client:
            score = client.get_city_score(city=city)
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
    try:
        with MI8Client() as client:
            cities = client.get_top_cities(limit=limit)
            return {"cities": cities, "count": len(cities)}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to MI8 service: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
