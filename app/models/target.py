from sqlalchemy import Column, String, Text, JSON
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, TimestampMixin


class Target(BaseModel, TimestampMixin):
    """Model representing a target URL with HTTP details."""

    name = Column(String(255), nullable=False)
    url = Column(String(2048), nullable=False)
    method = Column(String(10), nullable=False, default="GET")
    headers = Column(JSON, nullable=True)
    body_template = Column(Text, nullable=True)
    description = Column(String(500), nullable=True)

    schedules = relationship("Schedule", back_populates="target", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Target {self.name}: {self.method} {self.url}>"