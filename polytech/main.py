from fastapi import FastAPI
import psycopg2
import os
from dto import student as student_dto
from models import student

global connection

def init_db(connection):
    """Initialize the database connection and create tables if they don't exist"""
    connection.cursor().execute("""CREATE TABLE IF NOT EXISTS students (
        id SERIAL PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        firstname VARCHAR(255) NOT NULL,
        domain VARCHAR(255) NOT NULL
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
    



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
