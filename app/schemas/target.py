from typing import Dict, Optional, List, Any
from datetime import datetime
from pydantic import BaseModel, HttpUrl, Field


class TargetBase(BaseModel):
    """Base schema for Target."""
    
    name: str = Field(..., description="Name of the target", max_length=255)
    url: HttpUrl = Field(..., description="Target URL")
    method: str = Field("GET", description="HTTP method", pattern="^(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)$")
    headers: Optional[Dict[str, str]] = Field(None, description="HTTP headers")
    body_template: Optional[str] = Field(None, description="Request body template")
    description: Optional[str] = Field(None, description="Target description", max_length=500)


class TargetCreate(TargetBase):
    """Schema for creating a Target."""
    pass


class TargetUpdate(BaseModel):
    """Schema for updating a Target."""
    
    name: Optional[str] = Field(None, description="Name of the target", max_length=255)
    url: Optional[HttpUrl] = Field(None, description="Target URL")
    method: Optional[str] = Field(None, description="HTTP method", pattern="^(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)$")
    headers: Optional[Dict[str, str]] = Field(None, description="HTTP headers")
    body_template: Optional[str] = Field(None, description="Request body template")
    description: Optional[str] = Field(None, description="Target description", max_length=500)


class TargetInDB(TargetBase):
    """Schema for Target stored in the database."""
    
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TargetResponse(TargetInDB):
    """Schema for Target response."""
    pass