# Fitness Pledge API

A comprehensive FastAPI server for managing fitness pledges with Whoop device integration. Users can create pledges to complete fitness activities, and the system automatically evaluates completion based on Whoop device data.

## Features

- **FastAPI Framework**: Modern, fast web framework for building APIs
- **Comprehensive Middleware**: CORS, security headers, rate limiting, and structured logging
- **Authentication & Authorization**: JWT-based authentication with Whoop OAuth integration
- **Database Integration**: SQLModel with PostgreSQL support
- **Error Handling**: Custom exception handling with detailed error responses
- **Environment Configuration**: Pydantic settings with environment variable support
- **API Documentation**: Auto-generated OpenAPI/Swagger documentation
- **Rate Limiting**: Configurable rate limiting using SlowAPI
- **Health Checks**: Built-in health check endpoints

## Project Structure

```
api/
├── main.py                 # Main FastAPI application
├── config.py               # Configuration management
├── database.py             # Database connection and session management
├── auth.py                 # Authentication and authorization
├── exceptions.py           # Custom exceptions and error handling
├── middleware.py            # Custom middleware (CORS, security, logging, rate limiting)
├── schemas.py              # Pydantic schemas for request/response models
├── token_refresh_service.py # Scheduled WHOOP token refresh
├── routers/                # API route handlers
│   ├── auth.py             # Authentication routes
│   ├── users.py            # User management routes
│   ├── pledges.py          # Pledge management routes
│   └── whoop_auth.py       # Whoop OAuth routes
├── db/                     # Database models
│   └── models.py           # SQLModel database models
├── tests/                  # Test files
├── seeds/                  # Database seeding scripts
├── atlas/                  # Atlas migration configuration and files
│   ├── atlas.hcl           # Atlas configuration
│   └── migrations/         # Migration SQL files
├── scripts/                # Utility scripts
├── pyproject.toml          # Project dependencies
└── env.example             # Environment variables example
```

## Installation

1. **Install dependencies** (requires [uv](https://docs.astral.sh/uv/)):
   ```bash
   uv sync
   ```

2. **Set up environment variables**:
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Start PostgreSQL and run migrations**:
   ```bash
   # Start database
   docker compose up postgres -d

   # Apply migrations
   docker compose --profile migrate up
   ```

4. **Start the server**:
   ```bash
   uv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

## Database Management

The project uses [Atlas](https://atlasgo.io/) for database migrations. During development, a **single migration file** (`atlas/migrations/202509271937_init.sql`) is maintained — all schema changes are added to this file rather than creating new migrations.

### Apply Migrations

```bash
docker compose --profile migrate up
```

### Rollback Migrations

Rollback uses the companion down file (`202509271937_init.down.sql`) which drops all tables in reverse dependency order.

```bash
# Full rollback (drops all tables)
docker compose --profile rollback up

# Re-apply after rollback
docker compose --profile migrate up
```

### Seed Demo Data

```bash
# Via docker compose (runs migrations first)
docker compose --profile seed up

# Or directly
uv run wp-seed-demo
```

### Reset Database (rollback + migrate + seed)

```bash
docker compose --profile rollback up && \
docker compose --profile migrate up && \
docker compose --profile seed up
```

### Direct Atlas Commands

For finer-grained control, run Atlas directly (requires the `wellness_pledge_dev` database to exist for planning):

```bash
# Check migration status
docker run --rm --network=host \
  -v "$(pwd)/atlas:/workspace/atlas" -w /workspace/atlas \
  arigaio/atlas:latest migrate status \
  --url "postgres://wp_user:wp_password@localhost:5432/wellness_pledge?sslmode=disable" \
  --dir "file://migrations" \
  --revisions-schema "atlas_schema_revisions"

# Dry-run rollback (preview SQL without executing)
docker run --rm --network=host \
  -v "$(pwd)/atlas:/workspace/atlas" -w /workspace/atlas \
  arigaio/atlas:latest migrate down \
  --url "postgres://wp_user:wp_password@localhost:5432/wellness_pledge?sslmode=disable" \
  --dev-url "postgres://wp_user:wp_password@localhost:5432/wellness_pledge_dev?sslmode=disable" \
  --dir "file://migrations" \
  --revisions-schema "atlas_schema_revisions" \
  --dry-run

# Re-hash after editing migration files
docker run --rm \
  -v "$(pwd)/atlas:/workspace/atlas" -w /workspace/atlas \
  arigaio/atlas:latest migrate hash --env local
```

## Configuration

### Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `SECRET_KEY`: JWT secret key
- `WHOOP_CLIENT_ID`: Whoop OAuth client ID
- `WHOOP_CLIENT_SECRET`: Whoop OAuth client secret
- `WHOOP_API_MODE`: `production` or `mock` (use mock for development without real WHOOP credentials)
- `WHOOP_MOCK_URL`: URL for the mock WHOOP service (default: `http://localhost:8001`)
- `CORS_ORIGINS`: Allowed CORS origins
- `RATE_LIMIT_ENABLED`: Enable/disable rate limiting (default: true)
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

### Security Features

- **JWT Authentication**: Secure token-based authentication
- **CORS Protection**: Configurable cross-origin resource sharing
- **Rate Limiting**: Prevents abuse with configurable limits
- **Security Headers**: XSS protection, content type sniffing prevention
- **Input Validation**: Pydantic model validation for all inputs

## API Endpoints

### Authentication
- `GET /v1/auth/whoop/authorize` - Initiate Whoop OAuth flow
- `GET /v1/auth/whoop/callback` - Handle OAuth callback
- `POST /v1/auth/refresh` - Refresh access token
- `POST /v1/auth/logout` - Logout user

### Users
- `GET /v1/users/me` - Get current user profile
- `PUT /v1/users/me` - Update current user profile
- `GET /v1/users` - List all users (with pagination)
- `GET /v1/users/{user_id}` - Get user by ID

### Pledges
- `GET /v1/pledges` - List pledges (with filtering and pagination)
- `GET /v1/pledges/public` - List public pledges (no auth required)
- `GET /v1/pledges/evaluation-presets` - List evaluation presets (no auth required)
- `POST /v1/pledges` - Create new pledge
- `GET /v1/pledges/{pledge_id}` - Get pledge by ID
- `PUT /v1/pledges/{pledge_id}` - Update pledge
- `DELETE /v1/pledges/{pledge_id}` - Cancel pledge

### System
- `GET /health` - Health check endpoint
- `GET /` - Root endpoint

## Development

### Running in Development Mode

```bash
# Install dependencies
uv sync

# Set up environment
cp env.example .env
# Edit .env with your settings

# Start database
docker compose up postgres -d

# Apply migrations
docker compose --profile migrate up

# Start with auto-reload
uv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=.

# Run specific test file
uv run pytest tests/test_models_with_seed_data.py
```

Tests use [testcontainers](https://testcontainers-python.readthedocs.io/) to spin up a PostgreSQL instance automatically — no manual database setup required.

## API Documentation

Once the server is running, you can access:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

## Monitoring and Logging

The application includes comprehensive logging with structured JSON output via structlog:

- **Request/Response Logging**: All API requests and responses
- **Error Logging**: Detailed error information with stack traces
- **Performance Logging**: Request processing times
- **Security Logging**: Authentication and authorization events
