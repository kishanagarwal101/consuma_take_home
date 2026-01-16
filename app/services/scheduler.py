import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from sqlalchemy.orm import Session

from app.utils.config import get_settings
from app.database import get_db
from app.models import Schedule, ScheduleType, ScheduleStatus
from app.services.job_handler import execute_scheduled_job

logger = logging.getLogger(__name__)
settings = get_settings()


class SchedulerService:
    """Service for managing scheduled jobs."""

    def __init__(self):
        """Initialize the scheduler service."""
        self.scheduler = None

    def initialize(self, db_url=None):
        """Initialize the scheduler with memory jobstore.
        
        Args:
            db_url: Database URL (not used with memory store, kept for compatibility)
        """
        # Configure job stores - use memory store for single source of truth
        jobstores = {
            'default': MemoryJobStore()
        }
        
        # Configure executors
        executors = {
            'default': ThreadPoolExecutor(max_workers=settings.MAX_WORKERS)
        }
        
        # Create and configure the scheduler
        self.scheduler = BackgroundScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults={
                'coalesce': False,
                'max_instances': 1
            }
        )
        
        logger.info("Scheduler initialized")
    
    def start(self):
        """Start the scheduler."""
        if self.scheduler:
            self.scheduler.start()
            logger.info("Scheduler started")
            
            # Recover jobs from database
            self.recover_jobs()
        else:
            logger.error("Cannot start scheduler: not initialized")
    
    def shutdown(self):
        """Shutdown the scheduler."""
        if self.scheduler:
            self.scheduler.shutdown()
            logger.info("Scheduler shutdown")
    
    def add_job(self, schedule_id, target_id, schedule_type, **kwargs):
        """Add a job to the scheduler.
        
        Args:
            schedule_id: ID of the schedule
            target_id: ID of the target
            schedule_type: Type of schedule (interval or window)
            **kwargs: Additional parameters for the schedule
            
        Returns:
            Job ID
        """
        if not self.scheduler:
            logger.error("Cannot add job: scheduler not initialized")
            return None
        
        if schedule_type == ScheduleType.INTERVAL:
            # Get interval seconds
            interval_seconds = kwargs.get("interval_seconds")
            if not interval_seconds:
                logger.error(f"Cannot add job for schedule {schedule_id}: missing interval_seconds")
                return None
            
            # Create interval trigger
            trigger = IntervalTrigger(seconds=interval_seconds)
            
            # Add job
            job = self.scheduler.add_job(
                execute_scheduled_job,
                trigger=trigger,
                args=[schedule_id],
                id=f"schedule_{schedule_id}",
                replace_existing=True,
                coalesce=True,
                misfire_grace_time=60,  # Allow 60 seconds of misfire grace time
            )
            
            logger.info(f"Added interval job for schedule {schedule_id} with interval {interval_seconds}s")
            
        elif schedule_type == ScheduleType.WINDOW:
            # Get duration seconds
            duration_seconds = kwargs.get("duration_seconds")
            if not duration_seconds:
                logger.error(f"Cannot add job for schedule {schedule_id}: missing duration_seconds")
                return None
            
            # Get start time
            start_time = kwargs.get("start_time") or datetime.utcnow()
            
            # Calculate end time
            end_time = kwargs.get("end_time") or (start_time + timedelta(seconds=duration_seconds))
            
            # Create interval trigger with 1-second interval
            trigger = IntervalTrigger(seconds=1)
            
            # Add job
            job = self.scheduler.add_job(
                execute_scheduled_job,
                trigger=trigger,
                args=[schedule_id],
                id=f"schedule_{schedule_id}",
                replace_existing=True,
                coalesce=True,
                misfire_grace_time=60,  # Allow 60 seconds of misfire grace time
                start_date=start_time,
                end_date=end_time,
            )
            
            logger.info(f"Added window job for schedule {schedule_id} with duration {duration_seconds}s")
            
        else:
            logger.error(f"Cannot add job for schedule {schedule_id}: unknown schedule type {schedule_type}")
            return None
        
        # Return job ID
        return job.id
    
    def remove_job(self, job_id):
        """Remove a job from the scheduler.
        
        Args:
            job_id: ID of the job to remove
            
        Returns:
            True if the job was removed, False otherwise
        """
        if not self.scheduler:
            logger.error("Cannot remove job: scheduler not initialized")
            return False
        
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"Removed job {job_id}")
            return True
        except Exception as e:
            logger.error(f"Error removing job {job_id}: {e}")
            return False
    
    def pause_job(self, job_id):
        """Pause a job in the scheduler.
        
        Args:
            job_id: ID of the job to pause
            
        Returns:
            True if the job was paused, False otherwise
        """
        if not self.scheduler:
            logger.error("Cannot pause job: scheduler not initialized")
            return False
        
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"Paused job {job_id}")
            return True
        except Exception as e:
            logger.error(f"Error pausing job {job_id}: {e}")
            return False
    
    def resume_job(self, job_id):
        """Resume a paused job in the scheduler.
        
        Args:
            job_id: ID of the job to resume
            
        Returns:
            True if the job was resumed, False otherwise
        """
        if not self.scheduler:
            logger.error("Cannot resume job: scheduler not initialized")
            return False
        
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"Resumed job {job_id}")
            return True
        except Exception as e:
            logger.error(f"Error resuming job {job_id}: {e}")
            return False
    
    def recover_jobs(self):
        """Recover jobs from the database.
        
        With memory jobstore, we rebuild all active schedules from the database on startup.
        This eliminates synchronization issues between APScheduler and application database.
        """
        if not self.scheduler:
            logger.error("Cannot recover jobs: scheduler not initialized")
            return
        
        logger.info("Rebuilding all jobs from database (memory store)")
        
        try:
            with get_db() as db:
                # Get all active schedules with robust enum handling
                schedules = []
                try:
                    # Try using the enum value first
                    schedules = db.query(Schedule).filter(Schedule.status == ScheduleStatus.ACTIVE).all()
                    logger.info(f"Found {len(schedules)} active schedules using enum")
                except Exception as e:
                    logger.warning(f"Error querying schedules with enum: {e}")
                    try:
                        # Fallback to string value
                        schedules = db.query(Schedule).filter(Schedule.status == "active").all()
                        logger.info(f"Found {len(schedules)} active schedules using string")
                    except Exception as e2:
                        logger.error(f"Error querying schedules with string: {e2}")
                        return
                
                recovered_count = 0
                failed_count = 0
                
                for schedule in schedules:
                    try:
                        logger.info(f"Recovering job for schedule {schedule.id} ({schedule.name})")
                        
                        # Validate schedule has required fields
                        if not schedule.target_id:
                            logger.warning(f"Schedule {schedule.id} has no target_id, skipping")
                            continue
                        
                        # Handle different schedule types
                        job_id = None
                        if str(schedule.schedule_type).lower() == "interval" or schedule.schedule_type == ScheduleType.INTERVAL:
                            if not schedule.interval_seconds:
                                logger.warning(f"Interval schedule {schedule.id} missing interval_seconds, skipping")
                                continue
                            
                            job_id = self.add_job(
                                schedule_id=schedule.id,
                                target_id=schedule.target_id,
                                schedule_type=ScheduleType.INTERVAL,
                                interval_seconds=schedule.interval_seconds,
                            )
                            
                        elif str(schedule.schedule_type).lower() == "window" or schedule.schedule_type == ScheduleType.WINDOW:
                            if not schedule.duration_seconds:
                                logger.warning(f"Window schedule {schedule.id} missing duration_seconds, skipping")
                                continue
                            
                            job_id = self.add_job(
                                schedule_id=schedule.id,
                                target_id=schedule.target_id,
                                schedule_type=ScheduleType.WINDOW,
                                duration_seconds=schedule.duration_seconds,
                                start_time=schedule.start_time,
                                end_time=schedule.end_time,
                            )
                        else:
                            logger.warning(f"Unknown schedule type for schedule {schedule.id}: {schedule.schedule_type}")
                            continue
                        
                        if job_id:
                            # Update job_id in database if it changed
                            if schedule.job_id != job_id:
                                schedule.job_id = job_id
                                db.commit()
                            recovered_count += 1
                            logger.info(f"Successfully recovered schedule {schedule.id}")
                        else:
                            logger.error(f"Failed to add job for schedule {schedule.id}")
                            failed_count += 1
                            
                    except Exception as e:
                        logger.exception(f"Error recovering schedule {schedule.id}: {e}")
                        failed_count += 1
                        continue
                
                logger.info(f"Job recovery completed: {recovered_count} recovered, {failed_count} failed")
                
        except Exception as e:
            logger.exception(f"Critical error during job recovery: {e}")
            # Don't raise the exception - we want the scheduler to start even if recovery fails
    
    def cleanup_all_jobs(self):
        """Remove all APScheduler jobs. Useful for debugging or fresh start."""
        try:
            jobs = self.scheduler.get_jobs()
            logger.info(f"Removing all {len(jobs)} APScheduler jobs")
            for job in jobs:
                self.scheduler.remove_job(job.id)
            logger.info("All APScheduler jobs removed")
        except Exception as e:
            logger.error(f"Error removing all jobs: {e}")


# Create a singleton instance
scheduler_service = SchedulerService()