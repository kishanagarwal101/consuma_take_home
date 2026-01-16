from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship
import enum

from app.models.base import BaseModel, TimestampMixin


class ScheduleType(str, enum.Enum):
    """Enum for schedule types."""

    INTERVAL = "interval"  
    WINDOW = "window"      


class ScheduleStatus(str, enum.Enum):
    """Enum for schedule status."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class Schedule(BaseModel, TimestampMixin):
    """Model representing a schedule for HTTP requests."""

    name = Column(String(255), nullable=False)
    target_id = Column(Integer, ForeignKey("target.id", ondelete="CASCADE"), nullable=False)
    schedule_type = Column(Enum(ScheduleType, values_callable=lambda obj: [e.value for e in obj]), nullable=False)
    
    interval_seconds = Column(Integer, nullable=True)
    
    duration_seconds = Column(Integer, nullable=True)
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    
    status = Column(Enum(ScheduleStatus, values_callable=lambda obj: [e.value for e in obj]), nullable=False, default=ScheduleStatus.ACTIVE)
    job_id = Column(String(255), nullable=True)
    next_run = Column(DateTime, nullable=True)  # Track next execution time  
    
    target = relationship("Target", back_populates="schedules")
    runs = relationship("Run", back_populates="schedule", cascade="all, delete-orphan")

    def __repr__(self):
        if self.schedule_type == ScheduleType.INTERVAL:
            return f"<Schedule {self.name}: {self.schedule_type} {self.interval_seconds}s>"
        else:
            return f"<Schedule {self.name}: {self.schedule_type} {self.duration_seconds}s>"