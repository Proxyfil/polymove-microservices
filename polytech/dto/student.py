from pydantic import BaseModel
from typing import Optional

class CreateStudentDto(BaseModel): 
    firstname: str = None
    name: str = None
    domain: str = None

class UpdateStudentDto(BaseModel):
    firstname: Optional[str] = None
    name: Optional[str] = None
    domain: Optional[str] = None

class GetStudentDto(BaseModel):
    id: int = None