from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from typing import List
import logging
from datetime import datetime, timedelta

from app.api.dependencies import get_db
from app.models import Schedule, ScheduleStatus, ScheduleType
from app.schemas import ScheduleCreate, ScheduleUpdate, ScheduleResponse
from app.services.scheduler import scheduler_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/schedules",
    tags=["schedules"],
)


@router.post("/", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_schedule(schedule: ScheduleCreate, db: Session = Depends(get_db)):
    """Create a new schedule."""
    # Calculate next_run time based on schedule type
    next_run = None
    if schedule.schedule_type == ScheduleType.INTERVAL:
        next_run = datetime.utcnow() + timedelta(seconds=schedule.interval_seconds or 0)
    elif schedule.schedule_type == ScheduleType.WINDOW:
        next_run = schedule.start_time or datetime.utcnow()
    
    db_schedule = Schedule(
        name=schedule.name,
        target_id=schedule.target_id,
        schedule_type=schedule.schedule_type,
        interval_seconds=schedule.interval_seconds,
        duration_seconds=schedule.duration_seconds,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        status=ScheduleStatus.ACTIVE,
        next_run=next_run,
    )
    db.add(db_schedule)
    db.commit()
    db.refresh(db_schedule)
    
    # Add job to scheduler
    job_id = scheduler_service.add_job(
        schedule_id=db_schedule.id,
        target_id=db_schedule.target_id,
        schedule_type=db_schedule.schedule_type,
        interval_seconds=db_schedule.interval_seconds,
        duration_seconds=db_schedule.duration_seconds,
        start_time=db_schedule.start_time,
        end_time=db_schedule.end_time,
    )
    
    if not job_id:
        raise HTTPException(
            status_code=500,
            detail="Failed to add job to scheduler",
        )
    
    # Update job_id in database
    db_schedule.job_id = job_id
    db.commit()
    db.refresh(db_schedule)
    
    return db_schedule


@router.get("/", response_model=List[ScheduleResponse])
def get_schedules(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all schedules."""
    schedules = db.query(Schedule).offset(skip).limit(limit).all()
    return schedules


@router.get("/{schedule_id}", response_model=ScheduleResponse)
def get_schedule(schedule_id: int, db: Session = Depends(get_db)):
    """Get a specific schedule by ID."""
    schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return schedule


@router.put("/{schedule_id}", response_model=ScheduleResponse)
def update_schedule(schedule_id: int, schedule: ScheduleUpdate, db: Session = Depends(get_db)):
    """Update a schedule."""
    db_schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if db_schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    update_data = schedule.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(db_schedule, key, value)
    
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)):
    """Delete a schedule."""
    db_schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if db_schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    # Remove job from scheduler if exists
    if db_schedule.job_id:
        success = scheduler_service.remove_job(db_schedule.job_id)
        if not success:
            logger.warning(f"Failed to remove job {db_schedule.job_id} from scheduler")
    
    db.delete(db_schedule)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{schedule_id}/pause", response_model=ScheduleResponse)
def pause_schedule(schedule_id: int, db: Session = Depends(get_db)):
    """Pause a schedule."""
    db_schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if db_schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    if db_schedule.status == ScheduleStatus.PAUSED:
        raise HTTPException(status_code=400, detail="Schedule is already paused")
    
    # Pause job in scheduler
    if db_schedule.job_id:
        success = scheduler_service.pause_job(db_schedule.job_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to pause job in scheduler")
    
    db_schedule.status = ScheduleStatus.PAUSED
    db.commit()
    db.refresh(db_schedule)
    return db_schedule


@router.post("/{schedule_id}/resume", response_model=ScheduleResponse)
def resume_schedule(schedule_id: int, db: Session = Depends(get_db)):
    """Resume a schedule."""
    db_schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if db_schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    if db_schedule.status == ScheduleStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Schedule is already active")
    
    # Resume job in scheduler
    if db_schedule.job_id:
        success = scheduler_service.resume_job(db_schedule.job_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to resume job in scheduler")
    else:
        # If job_id is missing, create a new job
        job_id = scheduler_service.add_job(
            schedule_id=db_schedule.id,
            target_id=db_schedule.target_id,
            schedule_type=db_schedule.schedule_type,
            interval_seconds=db_schedule.interval_seconds,
            duration_seconds=db_schedule.duration_seconds,
            start_time=db_schedule.start_time,
            end_time=db_schedule.end_time,
        )
        
        if not job_id:
            raise HTTPException(status_code=500, detail="Failed to add job to scheduler")
        
        db_schedule.job_id = job_id
    
    db_schedule.status = ScheduleStatus.ACTIVE
    db.commit()
    db.refresh(db_schedule)
    return db_schedule