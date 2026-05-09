# WHOOP Mock Service

A synthetic WHOOP API service for testing and development. Provides realistic mock endpoints for OAuth authentication, user profiles, and fitness data (cycles, recovery, workouts) without requiring actual WHOOP credentials or API access.

## Features

- **OAuth2 Flow**: Complete authorization code and refresh token flow
- **User Profile**: Mock user profile data
- **Fitness Data**: Cycles, recovery, and workout endpoints with realistic data
- **Rate Limiting**: Configurable rate limiting to simulate API limits
- **Error Simulation**: Inject random errors for robustness testing
- **Docker Support**: Containerized for easy integration testing
- **OpenAPI Documentation**: Interactive API docs at `/docs`

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Start the service
docker compose up -d

# View logs
docker compose logs -f

# Stop the service
docker compose down
```

The service will be available at `http://localhost:8001`.

### Local Development

```bash
# Copy environment configuration
cp .env.example .env

# Install dependencies (requires Python 3.12+)
# Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync

# Run the service
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

## Configuration

Environment variables (see `.env.example`):

```bash
# Server settings
HOST=0.0.0.0
PORT=8001

# Mock OAuth credentials (any value works for testing)
MOCK_CLIENT_ID=mock_client_id
MOCK_CLIENT_SECRET=mock_client_secret

# JWT secret for token signing
JWT_SECRET=mock_jwt_secret_for_testing_only

# Rate limiting (requests per minute)
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=100

# Error simulation (percentage 0-100)
ERROR_SIMULATION_ENABLED=false
ERROR_RATE_PERCENT=0
```

## API Endpoints

### OAuth

- `GET /oauth/authorize` - OAuth authorization endpoint
- `POST /oauth/token` - Token exchange and refresh

### User

- `GET /v1/user/profile/basic` - Get user profile (requires auth)

### Fitness Data

- `GET /v1/cycle` - Get physiological cycles (requires auth)
- `GET /v1/recovery` - Get recovery data (requires auth)
- `GET /v1/workout` - Get workout data (requires auth)

### Utility

- `GET /health` - Health check endpoint
- `GET /` - Service information
- `GET /docs` - Interactive API documentation (Swagger UI)

## Usage Examples

### 1. OAuth Flow

```bash
# Step 1: Get authorization code
curl "http://localhost:8001/oauth/authorize?response_type=code&client_id=mock_client_id&redirect_uri=http://localhost:3000/callback&scope=read:profile%20read:cycles%20read:recovery%20read:workout%20offline&state=random_state"

# This returns a redirect to your callback URL with a code parameter
# Example: http://localhost:3000/callback?code=ABC123&state=random_state

# Step 2: Exchange code for tokens
curl -X POST http://localhost:8001/oauth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=authorization_code" \
  -d "code=ABC123" \
  -d "client_id=mock_client_id" \
  -d "client_secret=mock_client_secret" \
  -d "redirect_uri=http://localhost:3000/callback"

# Returns:
# {
#   "access_token": "eyJ...",
#   "token_type": "Bearer",
#   "expires_in": 3600,
#   "refresh_token": "eyJ...",
#   "scope": "read:profile read:cycles...",
#   "user_id": 12345
# }
```

### 2. Get User Profile

```bash
curl http://localhost:8001/v1/user/profile/basic \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Returns:
# {
#   "user_id": 12345,
#   "email": "user12345@example.com",
#   "first_name": "Test",
#   "last_name": "User"
# }
```

### 3. Get Workout Data

```bash
curl "http://localhost:8001/v1/workout?limit=5" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Returns:
# {
#   "records": [
#     {
#       "id": 3000,
#       "user_id": 12345,
#       "start": "2025-10-27T12:00:00Z",
#       "end": "2025-10-27T12:45:00Z",
#       "sport_id": 1,
#       "score": {
#         "strain": 10.5,
#         "average_heart_rate": 135,
#         "max_heart_rate": 170,
#         ...
#       }
#     }
#   ],
#   "next_token": null
# }
```

### 4. Refresh Token

```bash
curl -X POST http://localhost:8001/oauth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=refresh_token" \
  -d "refresh_token=YOUR_REFRESH_TOKEN" \
  -d "client_id=mock_client_id" \
  -d "client_secret=mock_client_secret"
```

## Integration with Main Application

To use the mock service with your main application:

1. **Start the mock service** on port 8001
2. **Configure your application** to use `http://localhost:8001` as the WHOOP API base URL
3. **Set OAuth credentials** to match the mock service (default: `mock_client_id` / `mock_client_secret`)

Example for the main API:

```bash
# In api/.env
WHOOP_API_BASE_URL=http://localhost:8001
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret
```

## Testing Features

### Rate Limiting

Enable rate limiting to test your application's handling of 429 errors:

```bash
# In .env
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=10  # Low limit for testing
```

### Error Simulation

Enable random errors to test error handling:

```bash
# In .env
ERROR_SIMULATION_ENABLED=true
ERROR_RATE_PERCENT=20  # 20% of requests will fail randomly
```

This will inject random 401, 500, and 503 errors.

## Testing with pytest

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=app --cov-report=html

# Run specific test file
uv run pytest tests/test_oauth.py -v
```

## Data Customization

The mock service generates realistic fitness data dynamically. To customize responses:

1. See `app/data_generator.py` for data generation logic
2. Modify parameters to match your test scenarios
3. Add fixture files in `app/fixtures/` for static test data

## Architecture

```
whoop-mock-service/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── models.py            # Pydantic models
│   ├── auth.py              # JWT and OAuth utilities
│   ├── middleware.py        # Rate limiting & error simulation
│   ├── data_generator.py    # Mock data generation
│   ├── fixtures/            # Static test data
│   └── routers/
│       ├── oauth.py         # OAuth endpoints
│       ├── user.py          # User profile endpoints
│       └── fitness.py       # Fitness data endpoints
├── tests/                   # Test suite
├── Dockerfile               # Container configuration
├── docker-compose.yml       # Docker Compose setup
└── pyproject.toml          # Python dependencies
```

## Differences from Real WHOOP API

While this mock service aims to be realistic, there are some differences:

1. **Authentication**: Accepts any client credentials matching the configured values
2. **User Data**: Returns generated data, not real user activity
3. **Pagination**: Simplified implementation without full pagination support
4. **Rate Limits**: Configurable but simpler than real API
5. **Data Consistency**: Generated data may not reflect real-world patterns

## Troubleshooting

### Service won't start

```bash
# Check if port 8001 is already in use
lsof -ti:8001

# Kill process using the port
kill -9 $(lsof -ti:8001)
```

### Token validation fails

- Ensure you're using the same `JWT_SECRET` across service restarts
- Check that the token hasn't expired (default: 1 hour)
- Verify the `Authorization: Bearer` header format

### No data returned

- Check that you're authenticated (valid Bearer token)
- Verify the endpoint path matches the API docs
- Check logs: `docker compose logs -f`

## Contributing

To add new endpoints or modify behavior:

1. Update models in `app/models.py`
2. Add router in `app/routers/`
3. Register router in `app/main.py`
4. Update this README with examples
5. Add tests in `tests/`

## License

Part of the Wellness Pledge application suite.
