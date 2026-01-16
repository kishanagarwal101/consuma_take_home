# Consuma Scheduler

A backend service that lets users schedule HTTP requests to external targets - "cron for API calls".

## Overview

Consuma Scheduler is a Python-based service that allows users to:
- Define targets (URL + method + headers + optional body template)
- Create schedules that trigger requests against targets
- Observe runs and attempts (what happened, when, why)
- Pause/resume schedules

## Implementation Plan

### Phase 1: System Architecture & Setup

**Tasks:**
- Set up project structure with FastAPI
- Configure PostgreSQL database with SQLAlchemy ORM
- Set up Docker and Docker Compose configuration
- Implement basic dependency injection system
- Create initial migration scripts

**Key Considerations:**
- Separation of concerns between API, scheduler, and execution
- Database connection pooling for performance
- Environment configuration for development/production

### Phase 2: Data Models & Persistence

**Tasks:**
- Implement Target model (URL, method, headers, body template)
- Implement Schedule model (interval/window types, parameters, status)
- Implement Run model (schedule reference, status, timestamps)
- Implement Attempt model (run reference, request/response details)
- Create database indexes for efficient querying

**Key Considerations:**
- Proper relationship modeling between entities
- Efficient indexing for high-volume tables (runs, attempts)
- Soft deletion strategy for historical data

### Phase 3: Core API Implementation

**Tasks:**
- Implement target management endpoints (create, read, update, delete)
- Implement schedule management endpoints (create, pause, resume, delete)
- Implement run/attempt query endpoints (filtering, pagination)
- Add input validation and error handling
- Create OpenAPI documentation

**Key Considerations:**
- Consistent error response format
- Rate limiting for API endpoints
- Authentication/authorization (future enhancement)

### Phase 4: Scheduler & Execution Engine

**Tasks:**
- Implement scheduler service using APScheduler
- Create execution engine with async HTTP client
- Implement schedule persistence and recovery mechanism
- Add concurrency control for simultaneous executions
- Implement timeout and retry policies

**Key Considerations:**
- Graceful handling of server restarts
- Prevention of duplicate request execution
- Efficient use of connection pooling
- Proper classification of different error types

### Phase 5: Observability & Metrics

**Tasks:**
- Implement structured logging across the application
- Create JSON metrics endpoint
- Add health check endpoint
- Implement basic dashboard for monitoring
- Create alerting mechanism for critical failures

**Key Considerations:**
- Performance impact of metrics collection
- Log rotation and retention policies
- Useful aggregation of metrics for monitoring

### Phase 6: Testing & Validation

**Tasks:**
- Write unit tests for core business logic
- Create integration tests for end-to-end flows
- Implement load testing for concurrent schedules
- Add failure testing for recovery scenarios
- Set up CI/CD pipeline for automated testing

**Key Considerations:**
- Test coverage for edge cases
- Mocking of external dependencies
- Performance testing under load

### Phase 7: Containerization & Deployment

**Tasks:**
- Finalize Dockerfile with multi-stage build
- Complete Docker Compose configuration
- Create production deployment documentation
- Implement backup and restore procedures
- Add monitoring and alerting setup

**Key Considerations:**
- Security hardening of containers
- Resource limits and scaling strategies
- Persistent volume management

## Running Locally

### Prerequisites
- Docker and Docker Compose
- Python 3.9+ (for development outside Docker)

### Quick Start
1. Clone the repository
2. Run `docker-compose up`
3. Access the API at http://localhost:8000
4. View API documentation at http://localhost:8000/docs

### Development Setup
1. Create a virtual environment: `python -m venv venv`
2. Activate the virtual environment: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
3. Install dependencies: `pip install -r requirements.txt`
4. Run migrations: `alembic upgrade head`
5. Start the application: `uvicorn app.main:app --reload`

## Key Design Decisions & Tradeoffs

### Scheduling Mechanism
- Using APScheduler for reliability and persistence
- In-memory scheduler with database backup for recovery
- Tradeoff: Slightly higher memory usage for better performance

### Database Choice
- PostgreSQL for ACID compliance and advanced querying
- SQLAlchemy ORM for type safety and migration support
- Tradeoff: Higher resource usage compared to NoSQL alternatives

### Concurrency Model
- Async execution for high throughput
- Connection pooling for database and HTTP clients
- Tradeoff: More complex error handling but better scalability

### Error Handling
- Detailed classification of different failure types
- Automatic retries for transient failures
- Tradeoff: Additional processing overhead for better observability

## Future Enhancements for Production

### Scaling
- Implement horizontal scaling with multiple scheduler instances
- Add Redis for distributed locking and coordination
- Consider separating API and scheduler services

### Security
- Add authentication and authorization
- Implement rate limiting and request validation
- Add audit logging for security events

### Reliability
- Implement circuit breakers for external targets
- Add dead letter queue for failed executions
- Implement more sophisticated retry strategies

### Monitoring
- Enhanced metrics and dashboards
- Anomaly detection for failure patterns
- Alerting integration with common platforms

### Features
- Webhook notifications for schedule events
- Custom retry policies per schedule
- Request templating with variables
- Schedule dependencies and workflows