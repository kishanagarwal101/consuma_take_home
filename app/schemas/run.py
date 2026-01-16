from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class RunStatus(str, Enum):
    """Enum for run status."""
    
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ErrorType(str, Enum):
    """Enum for error types."""
    
    TIMEOUT = "timeout"
    DNS = "dns"
    CONNECTION = "connection"
    HTTP_4XX = "4xx"
    HTTP_5XX = "5xx"
    UNKNOWN = "unknown"


class AttemptBase(BaseModel):
    """Base schema for Attempt."""
    
    timestamp: datetime = Field(..., description="Timestamp of the attempt")
    status_code: Optional[int] = Field(None, description="HTTP status code")
    latency: Optional[float] = Field(None, description="Request latency in seconds")
    response_size: Optional[int] = Field(None, description="Response size in bytes")
    error_type: Optional[ErrorType] = Field(None, description="Type of error if any")
    request_headers: Optional[Dict[str, str]] = Field(None, description="Request headers")
    request_body: Optional[str] = Field(None, description="Request body")
    response_headers: Optional[Dict[str, str]] = Field(None, description="Response headers")
    response_body: Optional[str] = Field(None, description="Response body")
    success: bool = Field(..., description="Whether the attempt was successful")


class AttemptCreate(AttemptBase):
    """Schema for creating an Attempt."""
    
    run_id: int = Field(..., description="ID of the run")


class AttemptInDB(AttemptBase):
    """Schema for Attempt stored in the database."""
    
    id: int
    run_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AttemptResponse(AttemptInDB):
    """Schema for Attempt response."""
    pass


class RunBase(BaseModel):
    """Base schema for Run."""
    
    schedule_id: int = Field(..., description="ID of the schedule")
    scheduled_time: datetime = Field(..., description="Scheduled time for the run")
    started_at: Optional[datetime] = Field(None, description="Time when the run started")
    completed_at: Optional[datetime] = Field(None, description="Time when the run completed")
    status: RunStatus = Field(..., description="Status of the run")


class RunCreate(RunBase):
    """Schema for creating a Run."""
    pass


class RunInDB(RunBase):
    """Schema for Run stored in the database."""
    
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RunResponse(RunInDB):
    """Schema for Run response."""
    pass


class RunDetailResponse(RunResponse):
    """Schema for detailed Run response including attempts."""
    
    attempts: List[AttemptResponse] = Field([], description="List of attempts for this run")

    class Config:
        from_attributes = True