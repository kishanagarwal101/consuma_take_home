import logging
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Target, Schedule, Run, Attempt, RunStatus, ErrorType
from app.services.executor import executor_service

logger = logging.getLogger(__name__)


class JobHandler:
    """Handler for executing scheduled jobs."""
    
    @staticmethod
    async def execute_job(schedule_id: int):
        """Execute a job for a schedule.
        
        Args:
            schedule_id: ID of the schedule to execute
        """
        logger.info(f"Executing job for schedule {schedule_id}")
        
        # Get database session
        with get_db() as db:
            # Get schedule with target
            schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
            if not schedule:
                logger.error(f"Schedule {schedule_id} not found")
                return
            
            # Get target
            target = db.query(Target).filter(Target.id == schedule.target_id).first()
            if not target:
                logger.error(f"Target {schedule.target_id} not found for schedule {schedule_id}")
                return
            
            # Create run record
            run = Run(
                schedule_id=schedule_id,
                status=RunStatus.IN_PROGRESS,
                scheduled_time=datetime.utcnow(),
                started_at=datetime.utcnow(),
            )
            db.add(run)
            db.commit()
            db.refresh(run)
            
            try:
                # Execute request
                result = await JobHandler.execute_request(db, run.id, target)
                
                # Update run status
                run.status = RunStatus.COMPLETED if result["success"] else RunStatus.FAILED
                run.completed_at = datetime.utcnow()
                db.commit()
                
                logger.info(f"Job execution completed for schedule {schedule_id}, run {run.id}")
                return result
            
            except Exception as e:
                logger.exception(f"Error executing job for schedule {schedule_id}: {e}")
                
                # Update run status
                run.status = RunStatus.FAILED
                run.completed_at = datetime.utcnow()
                db.commit()
                
                # Create failure attempt record
                attempt = Attempt(
                    run_id=run.id,
                    timestamp=datetime.utcnow(),
                    error_type=ErrorType.UNKNOWN,
                    success=False,
                )
                db.add(attempt)
                db.commit()
                
                return {"success": False, "error": str(e)}
    
    @staticmethod
    async def execute_request(db: Session, run_id: int, target: Target):
        """Execute a request to a target.
        
        Args:
            db: Database session
            run_id: ID of the run
            target: Target to execute request against
            
        Returns:
            Dict containing request metadata and response information
        """
        logger.info(f"Executing request for run {run_id} to target {target.id} ({target.url})")
        
        # Execute request
        result = await executor_service.execute_request(
            url=str(target.url),
            method=target.method,
            headers=target.headers,
            body=target.body_template,
        )
        
        # Create attempt record
        attempt = Attempt(
            run_id=run_id,
            timestamp=datetime.utcnow(),
            status_code=result.get("status_code"),
            latency=result.get("duration"),
            response_size=result.get("response_size"),
            error_type=result.get("error_type"),
            request_headers=target.headers,
            request_body=target.body_template,
            success=result.get("success", False),
        )
        db.add(attempt)
        db.commit()
        
        return result


# Create a function to be called by the scheduler
def execute_scheduled_job(schedule_id):
    """Function to be called by the scheduler.
    
    This function creates an event loop to run the async job handler.
    
    Args:
        schedule_id: ID of the schedule to execute
    """
    logger.info(f"Starting scheduled job for schedule {schedule_id}")
    
    try:
        # Create event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Run job handler
        result = loop.run_until_complete(JobHandler.execute_job(schedule_id))
        
        # Close loop
        loop.close()
        
        return result
    
    except Exception as e:
        logger.exception(f"Error in scheduled job for schedule {schedule_id}: {e}")
        return {"success": False, "error": str(e)}