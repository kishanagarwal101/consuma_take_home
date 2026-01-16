from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum


class ScheduleType(str, Enum):
    """Enum for schedule types."""
    
    INTERVAL = "interval"  # Run every interval_seconds
    WINDOW = "window"      # Run for duration_seconds


class ScheduleStatus(str, Enum):
    """Enum for schedule status."""
    
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class ScheduleBase(BaseModel):
    """Base schema for Schedule."""
    
    name: str = Field(..., description="Name of the schedule", max_length=255)
    target_id: int = Field(..., description="ID of the target")
    schedule_type: ScheduleType = Field(..., description="Type of schedule")
    interval_seconds: Optional[int] = Field(None, description="Interval in seconds (for INTERVAL type)")
    duration_seconds: Optional[int] = Field(None, description="Duration in seconds (for WINDOW type)")
    start_time: Optional[datetime] = Field(None, description="Start time (for WINDOW type)")
    end_time: Optional[datetime] = Field(None, description="End time (for WINDOW type)")

    @validator("interval_seconds")
    def validate_interval(cls, v, values):
        if values.get("schedule_type") == ScheduleType.INTERVAL and not v:
            raise ValueError("interval_seconds is required for INTERVAL schedule type")
        return v

    @validator("duration_seconds")
    def validate_duration(cls, v, values):
        if values.get("schedule_type") == ScheduleType.WINDOW and not v:
            raise ValueError("duration_seconds is required for WINDOW schedule type")
        return v


class ScheduleCreate(ScheduleBase):
    """Schema for creating a Schedule."""
    pass


class ScheduleUpdate(BaseModel):
    """Schema for updating a Schedule."""
    
    name: Optional[str] = Field(None, description="Name of the schedule", max_length=255)
    target_id: Optional[int] = Field(None, description="ID of the target")
    schedule_type: Optional[ScheduleType] = Field(None, description="Type of schedule")
    interval_seconds: Optional[int] = Field(None, description="Interval in seconds (for INTERVAL type)")
    duration_seconds: Optional[int] = Field(None, description="Duration in seconds (for WINDOW type)")
    start_time: Optional[datetime] = Field(None, description="Start time (for WINDOW type)")
    end_time: Optional[datetime] = Field(None, description="End time (for WINDOW type)")
    status: Optional[ScheduleStatus] = Field(None, description="Status of the schedule")


class ScheduleInDB(ScheduleBase):
    """Schema for Schedule stored in the database."""
    
    id: int
    status: ScheduleStatus
    next_run: Optional[datetime] = Field(None, description="Next execution time")
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScheduleResponse(ScheduleInDB):
    """Schema for Schedule response."""
    pass