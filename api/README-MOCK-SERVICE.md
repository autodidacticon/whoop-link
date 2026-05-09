# Using the WHOOP Mock Service with Backend API

This guide explains how to configure the backend API to use the WHOOP Mock Service for development and testing.

## Quick Start

### 1. Start the Mock Service

```bash
cd whoop-mock-service
uv run python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

The service will be available at `http://localhost:8001`.

### 2. Configure Backend API

Create or edit `api/.env`:

```bash
# Enable mock mode
WHOOP_API_MODE=mock
WHOOP_MOCK_URL=http://localhost:8001

# Use mock credentials
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret

# Other required settings
DATABASE_URL=postgresql://wp_user:wp_password@localhost:5432/wellness_pledge
SECRET_KEY=your-secret-key-here
```

### 3. Start the Backend API

```bash
cd api
uv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will now use the mock WHOOP service for all OAuth and user info requests.

## How It Works

The backend API dynamically configures WHOOP API endpoints based on the `WHOOP_API_MODE` environment variable:

**Production Mode** (default):
```bash
WHOOP_API_MODE=production
```
- Token URL: `https://api.prod.whoop.com/oauth/oauth2/token`
- Auth URL: `https://api.prod.whoop.com/oauth/oauth2/auth`
- Profile URL: `https://api.prod.whoop.com/developer/v1/user/profile/basic`

**Mock Mode** (testing):
```bash
WHOOP_API_MODE=mock
WHOOP_MOCK_URL=http://localhost:8001
```
- Token URL: `http://localhost:8001/oauth/token`
- Auth URL: `http://localhost:8001/oauth/authorize`
- Profile URL: `http://localhost:8001/v1/user/profile/basic`

## Testing

Run the integration test to verify the backend is correctly configured:

```bash
cd api
uv run python test_mock_integration.py
```

Expected output:
```
✅ All tests passed! Backend is correctly configured for mock service.
```

## What Gets Mocked

When using mock mode, the following API operations use the mock service:

1. **OAuth Authorization** (`/v1/auth/whoop/authorize`)
   - Generates mock authorization codes
   - Redirects to callback with mock codes

2. **Token Exchange** (`/v1/auth/whoop/callback`)
   - Exchanges mock authorization codes for mock access tokens
   - Creates/updates users with mock WHOOP data

3. **Token Refresh** (`/v1/auth/refresh`)
   - Refreshes mock access tokens using mock refresh tokens

4. **User Profile** (`/v1/auth/whoop/profile`)
   - Fetches mock user profile data from mock service

## Configuration Reference

### Environment Variables

| Variable | Description | Mock Value | Production Value |
|----------|-------------|------------|------------------|
| `WHOOP_API_MODE` | API mode selection | `mock` | `production` |
| `WHOOP_MOCK_URL` | Mock service URL | `http://localhost:8001` | N/A |
| `WHOOP_CLIENT_ID` | OAuth client ID | `mock_client_id` | Your real client ID |
| `WHOOP_CLIENT_SECRET` | OAuth client secret | `mock_client_secret` | Your real client secret |
| `WHOOP_API_BASE_URL` | Production API URL | N/A | `https://api.prod.whoop.com` |

### Code Location

The mock service integration is implemented in:
- **Configuration**: `api/config.py` - Environment variables and settings
- **OAuth Client**: `api/auth.py` - `WhoopOAuth` class with dynamic URL configuration
- **Auth Routes**: `api/routers/whoop_auth.py` - OAuth flow endpoints

## Switching Between Modes

### To Use Mock Service:
```bash
# In api/.env
WHOOP_API_MODE=mock
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret
```

Restart the backend API for changes to take effect.

### To Use Real WHOOP API:
```bash
# In api/.env
WHOOP_API_MODE=production
WHOOP_CLIENT_ID=your-real-client-id
WHOOP_CLIENT_SECRET=your-real-client-secret
```

Restart the backend API for changes to take effect.

## Logs

The backend logs the WHOOP API configuration on startup:

```json
{
  "event": "whoop_oauth_initialized",
  "mode": "mock",
  "base_url": "http://localhost:8001",
  "token_url": "http://localhost:8001/oauth/token",
  "auth_url": "http://localhost:8001/oauth/authorize",
  "profile_url": "http://localhost:8001/v1/user/profile/basic"
}
```

Check these logs to verify the correct mode is active.

## Troubleshooting

### "Connection refused" to mock service

Ensure the mock service is running:
```bash
lsof -ti:8001  # Should show a process ID
```

Start it if not running:
```bash
cd whoop-mock-service
uv run python -m uvicorn app.main:app --port 8001
```

### Still using production WHOOP API

1. Check `.env` file has `WHOOP_API_MODE=mock`
2. Restart the backend API (environment variables are loaded on startup)
3. Check startup logs for `whoop_oauth_initialized` event

### Authentication fails with mock service

1. Verify mock credentials match:
   - Backend: `WHOOP_CLIENT_ID=mock_client_id`
   - Frontend: `WHOOP_CLIENT_ID=mock_client_id`
2. Check mock service is responding: `curl http://localhost:8001/health`
3. Review backend logs for detailed error messages

## Integration Testing

The backend includes `test_mock_integration.py` which tests:
- Configuration loading in mock mode
- Authorization URL generation
- OAuth code exchange
- Token validation
- User profile fetching
- Token refresh

This test runs independently and doesn't require a database or the main API server.

## See Also

- Frontend mock service setup: `application/README-MOCK-SERVICE.md`
- Mock service documentation: `whoop-mock-service/README.md`
- Main project documentation: `CLAUDE.md`
