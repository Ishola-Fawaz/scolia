from datetime import datetime

from pydantic import BaseModel, Field


class DeletionIn(BaseModel):
    password: str = Field(max_length=1024)


class DeletionOut(BaseModel):
    erase_on: datetime
