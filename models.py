from pydantic import BaseModel
from typing import Optional, Any
import uuid

class Task(BaseModel):
    id: str = str(uuid.uuid4())
    name: str
    description: Optional[str] = None
    status: str = "pending"
    result: Optional[Any] = None
    error: Optional[str] = None

class TaskResult(BaseModel):
    task_id: str
    status: str
    result: Optional[Any] = None
    error: Optional[str] = None
