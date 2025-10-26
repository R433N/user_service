#this will folder will define the base model for the event service

from pydantic import BaseModel
from datetime import datetime
from typing import Dict


class eventCreate(BaseModel):
    when: datetime
    source: str
    type: str
    payload: Dict
    user: str

    