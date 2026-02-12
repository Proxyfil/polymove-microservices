from pydantic import BaseModel

class CreateStudentDto(BaseModel): 
    firstname: str = None
    name: str = None
    domain: str = None

class GetStudentDto(BaseModel):
    id: int = None