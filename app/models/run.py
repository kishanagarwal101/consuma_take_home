from sqlalchemy import Column, Integer, ForeignKey, Enum, DateTime, JSON, Float, String, Text, Boolean
from sqlalchemy.orm import relationship
import enum

from app.models.base import BaseModel, TimestampMixin


class RunStatus(str, enum.Enum):
    """Enum for run status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ErrorType(str, enum.Enum):
    """Enum for error types."""

    TIMEOUT = "timeout"
    DNS = "dns"
    CONNECTION = "connection"
    HTTP_4XX = "4xx"
    HTTP_5XX = "5xx"
    UNKNOWN = "unknown"


class Run(BaseModel, TimestampMixin):
    """Model representing a scheduled execution run."""

    schedule_id = Column(Integer, ForeignKey("schedule.id", ondelete="CASCADE"), nullable=False)
    status = Column(Enum(RunStatus, values_callable=lambda obj: [e.value for e in obj]), nullable=False, default=RunStatus.PENDING)
    scheduled_time = Column(DateTime, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    schedule = relationship("Schedule", back_populates="runs")
    attempts = relationship("Attempt", back_populates="run", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Run {self.id}: {self.status}>"


class Attempt(BaseModel, TimestampMixin):
    """Model representing an attempt to execute a run."""

    run_id = Column(Integer, ForeignKey("run.id", ondelete="CASCADE"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    status_code = Column(Integer, nullable=True)
    latency = Column(Float, nullable=True)  # in seconds
    response_size = Column(Integer, nullable=True)  # in bytes
    error_type = Column(Enum(ErrorType, values_callable=lambda obj: [e.value for e in obj]), nullable=True)
    request_headers = Column(JSON, nullable=True)
    request_body = Column(Text, nullable=True)
    response_headers = Column(JSON, nullable=True)
    response_body = Column(Text, nullable=True)
    success = Column(Boolean, nullable=False, default=False)
    
    # Relationships
    run = relationship("Run", back_populates="attempts")

    def __repr__(self):
        return f"<Attempt {self.id}: {self.status_code or self.error_type}>"