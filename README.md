# Consuma Scheduler

A FastAPI-based HTTP request scheduler that allows users to schedule HTTP requests to external targets at specified intervals or time windows.

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)

### Running with Docker (Recommended)

1. Clone the repository and navigate to the project directory

2. Start the application:
```bash
docker-compose up --build
```

3. The API will be available at `http://localhost:8000`
4. Interactive API documentation at `http://localhost:8000/docs`

### Running Locally (Development)

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up PostgreSQL database or use SQLite for testing

3. Set environment variables:
```bash
export DATABASE_URL="postgresql://user:password@localhost:5432/consuma"
# Or leave unset to use SQLite
```

4. Run the application:
```bash
uvicorn app.main:app --reload
```

## API Usage

### 1. Create a Target
```bash
curl -X POST "http://localhost:8000/api/v1/targets" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "httpbin_test",
    "url": "https://httpbin.org/get",
    "method": "GET",
    "headers": {"Accept": "application/json"},
    "description": "Test target"
  }'
```

### 2. Create a Schedule
```bash
curl -X POST "http://localhost:8000/api/v1/schedules" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test_schedule",
    "target_id": 1,
    "schedule_type": "interval",
    "interval_seconds": 30
  }'
```

### 3. Monitor Execution
```bash
# View runs
curl "http://localhost:8000/api/v1/runs"

# View metrics
curl "http://localhost:8000/api/v1/metrics"
```

## Key Design Decisions

### 1. Hybrid Scheduler Architecture

**Decision**: Use APScheduler with MemoryJobStore + Application Database as single source of truth

**Rationale**: 
- Eliminates dual storage synchronization issues
- Leverages APScheduler's robust timing and edge case handling
- Maintains single source of truth in application database
- Jobs are rebuilt from database on startup, ensuring consistency

**Tradeoff**: Jobs are lost on crash but immediately recovered from database

### 2. Database Schema Design

**Decision**: Separate Run and Attempt entities with clear relationships

**Rationale**:
- Run represents a scheduled execution instance
- Attempt captures the actual HTTP request/response details
- Supports future retry logic (multiple attempts per run)
- Clear separation of scheduling concerns vs execution details

**Tradeoff**: Slightly more complex queries but better data modeling

### 3. Error Handling and Classification

**Decision**: Comprehensive error classification (timeout, DNS, connection, 4xx, 5xx, unknown)

**Rationale**:
- Enables better observability and debugging
- Supports different retry strategies based on error type
- Helps identify systemic vs transient issues

**Tradeoff**: More complex error handling code

### 4. Concurrency Control

**Decision**: 
- ThreadPoolExecutor with configurable max_workers (default: 10)
- max_instances=1 per schedule (prevents overlapping executions)
- coalesce=False (skip missed executions rather than queue them)

**Rationale**:
- Prevents resource exhaustion under high load
- Avoids thundering herd problems
- Predictable behavior under various failure scenarios

**Tradeoff**: May skip executions under heavy load, but system remains stable

### 5. Technology Choices

**FastAPI**: Modern async framework with automatic OpenAPI documentation
**SQLAlchemy**: Mature ORM with good PostgreSQL support
**APScheduler**: Battle-tested scheduling library with rich features
**httpx**: Modern async HTTP client with good error handling
**PostgreSQL**: Reliable ACID database with enum support

## Production Readiness

### Immediate Next Steps

1. **Configuration Management**
   - Externalize all configuration via environment variables
   - Add configuration validation and defaults
   - Support multiple environments (dev/staging/prod)

2. **Security**
   - Add authentication/authorization for API endpoints
   - Implement rate limiting to prevent abuse
   - Add input validation and sanitization
   - Use secrets management for sensitive configuration

3. **Monitoring and Observability**
   - Add structured logging with correlation IDs
   - Implement health checks for dependencies
   - Add Prometheus metrics export
   - Set up alerting for critical failures

4. **Database**
   - Add database migrations (Alembic)
   - Implement connection pooling
   - Add database backup and recovery procedures
   - Consider read replicas for metrics queries

### Scalability Improvements

1. **Horizontal Scaling**
   - Make scheduler stateless for multi-instance deployment
   - Implement distributed locking for schedule execution
   - Add load balancing and service discovery

2. **Performance Optimization**
   - Add database indexing strategy
   - Implement caching for frequently accessed data
   - Consider async database operations
   - Add request/response compression

3. **Reliability**
   - Implement circuit breakers for external requests
   - Add retry logic with exponential backoff
   - Implement graceful shutdown procedures
   - Add request timeouts and resource limits

### Advanced Features

1. **Enhanced Scheduling**
   - Support cron-style expressions
   - Add timezone support
   - Implement schedule dependencies
   - Add schedule templates and bulk operations

2. **Target Management**
   - Support authentication methods (OAuth, API keys)
   - Add request/response transformations
   - Implement target health monitoring
   - Support webhook callbacks

3. **Data Management**
   - Add data retention policies
   - Implement data archiving
   - Add export capabilities
   - Support schedule import/export

## Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   PostgreSQL     │    │   APScheduler   │
│   Web Server    │◄──►│   Database       │◄──►│   (Memory)      │
│                 │    │                  │    │                 │
│ • REST API      │    │ • Schedules      │    │ • Job Queue     │
│ • Validation    │    │ • Targets        │    │ • Timing        │
│ • Documentation │    │ • Runs/Attempts  │    │ • Execution     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                                               │
         │              ┌──────────────────┐            │
         └─────────────►│   HTTP Executor  │◄───────────┘
                        │                  │
                        │ • httpx client   │
                        │ • Error handling │
                        │ • Timeout mgmt   │
                        └──────────────────┘
```

The system maintains a clear separation of concerns with the database as the single source of truth, APScheduler handling timing precision, and the HTTP executor managing external requests with proper error handling and observability.