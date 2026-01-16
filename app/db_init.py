"""
Database initialization script.
This script creates all necessary tables if they don't exist.
"""

import logging
from sqlalchemy import inspect, text

from app.database import engine, SessionLocal
from app.models.base import BaseModel
from app.models.schedule import ScheduleType, ScheduleStatus
from app.models.run import RunStatus, ErrorType

logger = logging.getLogger(__name__)

def init_db():
    """Initialize the database by creating all tables if they don't exist."""
    logger.info("Initializing database...")
    
    # Check if tables already exist
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    
    if existing_tables:
        logger.info(f"Database already initialized with tables: {existing_tables}")
        return
    
    logger.info("Creating database tables and enums for the first time...")
    
    with SessionLocal() as db:
        try:
            # Create enum types with correct lowercase values
            db.execute(text("CREATE TYPE scheduletype AS ENUM ('interval', 'window');"))
            db.execute(text("CREATE TYPE schedulestatus AS ENUM ('active', 'paused', 'completed');"))
            db.execute(text("CREATE TYPE runstatus AS ENUM ('pending', 'in_progress', 'completed', 'failed');"))
            db.execute(text("CREATE TYPE errortype AS ENUM ('timeout', 'dns', 'connection', '4xx', '5xx', 'unknown');"))
            db.commit()
            logger.info("Enum types created successfully.")
            
            # Create all tables
            logger.info("Creating database tables.")
            BaseModel.metadata.create_all(bind=engine)
            logger.info("Database tables created successfully.")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error during database initialization: {e}")
            raise