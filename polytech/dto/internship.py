from pydantic import BaseModel

class CreateInternshipDto(BaseModel): 
    student_id: int
    offer_id: str

class InternshipResponseDto(BaseModel):
    id: int
    student_id: int
    offer_id: str
    status: str
    message: str
