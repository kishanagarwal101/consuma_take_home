from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.api.dependencies import get_db
from app.models import Run, Attempt, RunStatus
from app.schemas import RunResponse, RunDetailResponse

router = APIRouter(
    prefix="/runs",
    tags=["runs"],
)


@router.get("/", response_model=List[RunResponse])
def get_runs(
    schedule_id: Optional[int] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Get runs with optional filtering."""
    query = db.query(Run)
    
    # Apply filters
    if schedule_id:
        query = query.filter(Run.schedule_id == schedule_id)
    
    if start_time:
        query = query.filter(Run.scheduled_time >= start_time)
    
    if end_time:
        query = query.filter(Run.scheduled_time <= end_time)
    
    if status:
        try:
            run_status = RunStatus(status)
            query = query.filter(Run.status == run_status)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status value. Must be one of: {', '.join([s.value for s in RunStatus])}",
            )
    
    # Apply pagination
    runs = query.order_by(Run.scheduled_time.desc()).offset(skip).limit(limit).all()
    return runs


@router.get("/{run_id}", response_model=RunDetailResponse)
def get_run(run_id: int, db: Session = Depends(get_db)):
    """Get details of a specific run including attempt history."""
    run = db.query(Run).filter(Run.id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    
    # Get attempts for this run
    attempts = db.query(Attempt).filter(Attempt.run_id == run_id).order_by(Attempt.timestamp.desc()).all()
    
    # Create response with attempts included
    response = RunDetailResponse.model_validate(run)
    response.attempts = attempts
    
    return response