# Using the WHOOP Mock Service

This guide explains how to use the WHOOP Mock Service for development and testing without requiring real WHOOP API credentials.

## Quick Start

### 1. Start the Mock Service

```bash
cd whoop-mock-service
uv run python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

The service will be available at `http://localhost:8001` with interactive docs at `http://localhost:8001/docs`.

### 2. Configure Frontend

Edit `application/.env.local`:

```bash
# Enable mock mode
NEXT_PUBLIC_WHOOP_API_MODE=mock
NEXT_PUBLIC_WHOOP_MOCK_URL=http://localhost:8001

# Use mock credentials (or leave your existing ones)
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret

# Other required settings
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-secret-here
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/v1
```

### 3. Start the Application

```bash
cd application
npm run dev
```

Now when you click "Login with WHOOP", the authentication will use the mock service instead of the real WHOOP API.

## Features

- **Complete OAuth2 Flow**: Authorization code, token exchange, and refresh token support
- **Mock Data**: Realistic user profiles, cycles, recovery, and workout data
- **Customizable**: Edit JSON fixtures to match your test scenarios
- **No Real Credentials**: Works with `mock_client_id` / `mock_client_secret`
- **Rate Limiting**: Configurable rate limit simulation
- **Error Simulation**: Test error handling with configurable failure rates

## Switching Back to Production

To use the real WHOOP API again:

```bash
# In application/.env.local
NEXT_PUBLIC_WHOOP_API_MODE=production
WHOOP_CLIENT_ID=your-real-whoop-client-id
WHOOP_CLIENT_SECRET=your-real-whoop-client-secret
```

## Customizing Mock Data

Edit fixtures in `whoop-mock-service/app/fixtures/`:

- `users.json` - User profile data
- `cycles.json` - Physiological cycle data
- `recoveries.json` - Recovery scores and metrics
- `workouts.json` - Workout data with strain and heart rate

Changes take effect immediately without restarting the service.

## Testing

Run the integration test to verify the mock service is working:

```bash
cd whoop-mock-service
uv run python test_integration.py
```

Expected output:
```
✅ All tests passed! Mock service is working correctly.
```

## Troubleshooting

### "Connection refused" error

Make sure the mock service is running on port 8001:
```bash
lsof -ti:8001  # Should show a process ID
```

### Authentication still using real WHOOP API

Check that `NEXT_PUBLIC_WHOOP_API_MODE=mock` is set in `.env.local` and restart the Next.js dev server.

### Mock service shows "Module not found"

Install dependencies:
```bash
cd whoop-mock-service
uv sync
```

## More Information

See the mock service README at `whoop-mock-service/README.md` for complete documentation.
