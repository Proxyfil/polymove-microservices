from pydantic import BaseModel

class Student(BaseModel): 
    id: int = None
    firstname: str = None
    name: str = None
    domain: str = None