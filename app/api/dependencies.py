from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db_dependency

# Re-export database dependency
get_db = get_db_dependency