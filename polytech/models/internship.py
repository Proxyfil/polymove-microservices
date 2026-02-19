from pydantic import BaseModel

class Internship(BaseModel): 
    id: int = None
    student_id: int = None
    offer_id: str = None
    status: str = None  # "approved" or "rejected"
    message: str = None
