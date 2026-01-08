from datetime import datetime
from dataclasses import dataclass
from typing import Optional

@dataclass
class Application:
    id: int
    user_id: int
    user_name: str
    nickname: str
    age: int
    real_name: str
    source: str
    status: str  # pending, approved, rejected, called
    reason: Optional[str] = None
    reviewer_id: Optional[int] = None
    reviewer_name: Optional[str] = None
    created_at: datetime = None
    updated_at: datetime = None
    called_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None

@dataclass
class LogEntry:
    id: int
    action: str
    user_id: int
    user_name: str
    target_id: Optional[int] = None
    target_name: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime = None
