from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from app.api.dependencies import get_db
from app.models import Run, Schedule, Attempt, RunStatus, ScheduleStatus
from app.services.scheduler import scheduler_service

router = APIRouter(
    prefix="/metrics",
    tags=["metrics"],
)


@router.get("/")
async def get_metrics(db: Session = Depends(get_db)):
    """Get service metrics."""
    # Get counts from database
    total_targets = db.query(Schedule).count()
    active_schedules = db.query(Schedule).filter(Schedule.status == ScheduleStatus.ACTIVE).count()
    paused_schedules = db.query(Schedule).filter(Schedule.status == ScheduleStatus.PAUSED).count()
    completed_schedules = db.query(Schedule).filter(Schedule.status == ScheduleStatus.COMPLETED).count()
    
    total_runs = db.query(Run).count()
    pending_runs = db.query(Run).filter(Run.status == RunStatus.PENDING).count()
    in_progress_runs = db.query(Run).filter(Run.status == RunStatus.IN_PROGRESS).count()
    completed_runs = db.query(Run).filter(Run.status == RunStatus.COMPLETED).count()
    failed_runs = db.query(Run).filter(Run.status == RunStatus.FAILED).count()
    
    total_attempts = db.query(Attempt).count()
    successful_attempts = db.query(Attempt).filter(Attempt.success == True).count()
    failed_attempts = db.query(Attempt).filter(Attempt.success == False).count()
    
    # Get recent metrics (last 24 hours)
    yesterday = datetime.utcnow() - timedelta(days=1)
    recent_runs = db.query(Run).filter(Run.created_at >= yesterday).count()
    recent_successful_attempts = db.query(Attempt).filter(
        Attempt.created_at >= yesterday,
        Attempt.success == True
    ).count()
    recent_failed_attempts = db.query(Attempt).filter(
        Attempt.created_at >= yesterday,
        Attempt.success == False
    ).count()
    
    # Calculate success rate
    success_rate = 0
    if total_attempts > 0:
        success_rate = (successful_attempts / total_attempts) * 100
    
    # Get average latency
    avg_latency_result = db.query(Attempt).filter(Attempt.latency != None).with_entities(
        func.avg(Attempt.latency)
    ).scalar()
    avg_latency = float(avg_latency_result) if avg_latency_result is not None else 0
    
    # Return metrics
    return {
        "scheduler": {
            "active_schedules": active_schedules,
            "paused_schedules": paused_schedules,
            "completed_schedules": completed_schedules,
            "total_schedules": total_targets,
        },
        "runs": {
            "pending": pending_runs,
            "in_progress": in_progress_runs,
            "completed": completed_runs,
            "failed": failed_runs,
            "total": total_runs,
            "recent_24h": recent_runs,
        },
        "attempts": {
            "successful": successful_attempts,
            "failed": failed_attempts,
            "total": total_attempts,
            "success_rate": success_rate,
            "recent_successful_24h": recent_successful_attempts,
            "recent_failed_24h": recent_failed_attempts,
        },
        "performance": {
            "average_latency": avg_latency,
        }
    }
