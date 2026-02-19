from pydantic import BaseModel
from typing import List

class CreateNewsDto(BaseModel):
    name: str
    source: str
    date: str
    tags: List[str]
    city: str
    country: str
