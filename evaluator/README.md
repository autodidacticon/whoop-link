# Pledge Evaluator

Stateless evaluation engine for processing fitness pledges using RQ (Redis Queue).

## Overview

This service fetches active pledges from the main API and enqueues evaluation tasks. It uses RQ for job processing and does not maintain any internal state or database connections.

## Architecture

- **tasks.py**: Core task definitions for fetching and evaluating pledges
- **worker.py**: RQ worker that processes evaluation tasks
- **scheduler.py**: RQ scheduler for periodic pledge fetching
- **run_fetch.py**: Manual trigger script for testing

## Setup

1. Install dependencies:
```bash
uv sync
```

2. Generate API authentication token:
```bash
cd ../api
uv run python scripts/generate_evaluator_token.py
```

This creates a JWT token for the `evaluator-service` system account (automatically created via database migration). The token is valid for 1 year.

3. Configure environment variables:
```bash
cp .env.example .env
# Add the generated JWT token to BEARER_TOKEN in .env
```

4. Start Redis (required for RQ):
```bash
# Using docker-compose (recommended)
docker compose up -d

# Or using docker run
docker run -d -p 6379:6379 redis:7-alpine

# Or use existing Redis instance
```

## Running

### Start the Worker

The worker processes evaluation tasks from the queue:

```bash
uv run python worker.py
```

### Start the Scheduler

The scheduler automatically fetches active pledges every 15 minutes:

```bash
uv run python scheduler.py
```

### Manual Trigger

For testing, you can manually trigger the fetch task:

```bash
uv run python run_fetch.py
```

## Task Flow

1. **fetch_and_queue_active_pledges**:
   - Fetches all active pledges from the API (with pagination)
   - Enqueues an evaluation task for each pledge
   - Returns the count of pledges queued

2. **evaluate_pledge**:
   - Receives a pledge object
   - Evaluates completion based on criterion (STUB - not implemented)
   - Will update pledge status via API

## Environment Variables

- `API_BASE_URL`: URL of the main API (default: http://localhost:8000/v1)
- `BEARER_TOKEN`: JWT token for API authentication (required - generate with `cd ../api && uv run python scripts/generate_evaluator_token.py`)
- `REDIS_HOST`: Redis host (default: localhost)
- `REDIS_PORT`: Redis port (default: 6379)

## Authentication

The evaluator authenticates using a service account:
- **User**: `evaluator-service` (created via database migration)
- **Method**: JWT Bearer token (valid for 1 year)
- **Token generation**: Run `cd ../api && uv run python scripts/generate_evaluator_token.py`
- **Token rotation**: Re-generate and update `.env` before expiration (1 year)

## Testing

The evaluator includes comprehensive unit tests for all evaluation methods:

```bash
# Run all tests
uv run pytest tests/ -v

# Using the tests package directly
uv run python -m tests

# Run specific test
uv run pytest tests/test_evaluation_methods.py::test_running_distance_success_km -v
```

**Test Coverage**: 31 tests covering all evaluation criteria (running, cycling, strength training, heart rate zones, calories)

See [tests/README.md](tests/README.md) for detailed test documentation.

## Development

### Evaluation Methods

The following evaluation methods are implemented in `tasks.py`:

- ✅ **evaluate_running_distance** - Sum distances from running workouts (km, mi, m)
- ✅ **evaluate_running_duration** - Sum running time or count sessions
- ✅ **evaluate_cycling_distance** - Sum distances from cycling workouts
- ✅ **evaluate_cycling_duration** - Sum cycling time or count sessions
- ✅ **evaluate_strength_training_sessions** - Count strength training workouts
- ✅ **evaluate_heart_rate_zones** - Sum time in zones 4-5 (high intensity)
- ✅ **evaluate_calories_burned** - Sum calories/kilojoules across all workouts
- ⏸️ **evaluate_recovery_score** - Stubbed (requires recovery API endpoint)
- ⏸️ **evaluate_sleep_score** - Stubbed (not implemented)

### Adding New Evaluation Methods

1. Add method to `tasks.py` following the pattern:
   ```python
   def evaluate_new_criterion(workouts, target_value, target_unit) -> bool:
       # Implementation
       pass
   ```

2. Register in the dispatcher (`evaluate()` function)

3. Add comprehensive tests to `tests/test_evaluation_methods.py`
