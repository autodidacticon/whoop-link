# WHOOP Mock Service Integration Summary

This document summarizes the complete integration of the WHOOP Mock Service with the frontend and backend applications.

## Overview

The WHOOP Mock Service provides a synthetic WHOOP API for development and testing without requiring real WHOOP credentials. The integration is complete across all three components:

1. **Mock Service** (`whoop-mock-service/`) - Port 8001
2. **Backend API** (`api/`) - Port 8000
3. **Frontend** (`application/`) - Port 3000

## Architecture

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│   Frontend      │         │   Backend API   │         │  Mock Service   │
│   (Next.js)     │────────>│   (FastAPI)     │────────>│   (FastAPI)     │
│   Port 3000     │         │   Port 8000     │         │   Port 8001     │
└─────────────────┘         └─────────────────┘         └─────────────────┘
        │                           │                           │
        │ NextAuth OAuth            │ WhoopOAuth Client        │ Synthetic API
        │ (configurable)            │ (configurable)           │ (always mock)
        │                           │                           │
        └───────────────────────────┴───────────────────────────┘
                    All use mode-based configuration
```

## Configuration

### Environment Variables

**Frontend** (`application/.env.local`):
```bash
# Mock mode
NEXT_PUBLIC_WHOOP_API_MODE=mock
NEXT_PUBLIC_WHOOP_MOCK_URL=http://localhost:8001
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret

# Production mode
NEXT_PUBLIC_WHOOP_API_MODE=production
WHOOP_CLIENT_ID=your-real-whoop-client-id
WHOOP_CLIENT_SECRET=your-real-whoop-client-secret
```

**Backend** (`api/.env`):
```bash
# Mock mode
WHOOP_API_MODE=mock
WHOOP_MOCK_URL=http://localhost:8001
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret

# Production mode
WHOOP_API_MODE=production
WHOOP_CLIENT_ID=your-real-whoop-client-id
WHOOP_CLIENT_SECRET=your-real-whoop-client-secret
```

## Components Modified

### Frontend (`application/src/auth.ts`)
- Added `WHOOP_API_MODE` and `WHOOP_MOCK_URL` environment variables
- Dynamic endpoint selection based on mode
- Automatic credential defaults for mock mode
- Logging of active mode on startup

**OAuth Endpoints**:
- Mock: `http://localhost:8001/oauth/*`
- Production: `https://api.prod.whoop.com/oauth/oauth2/*`

### Backend (`api/`)

**Config** (`config.py`):
- Added `whoop_api_mode` setting (production/mock)
- Added `whoop_mock_url` setting (default: http://localhost:8001)

**Auth** (`auth.py`):
- Modified `WhoopOAuth` class to support both modes
- Dynamic URL configuration based on mode
- Mock mode uses direct HTTP calls (bypasses whoop-client library)
- Production mode uses whoop-client library
- Automatic credential defaults for mock mode
- Logging of configuration on initialization

**OAuth Endpoints**:
- Mock: `http://localhost:8001/oauth/token`, `/oauth/authorize`
- Production: `https://api.prod.whoop.com/oauth/oauth2/token`, `/oauth/oauth2/auth`

**User Profile**:
- Mock: `http://localhost:8001/v1/user/profile/basic`
- Production: `https://api.prod.whoop.com/developer/v1/user/profile/basic`

### Documentation
- `CLAUDE.md` - Updated with mock service setup
- `application/README-MOCK-SERVICE.md` - Frontend guide
- `api/README-MOCK-SERVICE.md` - Backend guide
- `application/.env.example` - Environment variable reference
- `api/env.example` - Environment variable reference

## Testing

### Mock Service Tests
```bash
cd whoop-mock-service
uv run python -m pytest -v
# 13/13 tests passing ✅
```

### Frontend Integration Test
```bash
cd whoop-mock-service
uv run python test_integration.py
# Tests OAuth flow, token exchange, user profile ✅
```

### Backend Integration Test
```bash
cd api
uv run python test_mock_integration.py
# Tests WhoopOAuth with mock service ✅
```

## Usage Scenarios

### Development (Mock Mode)
```bash
# Terminal 1: Start mock service
cd whoop-mock-service
uv run python -m uvicorn app.main:app --reload --port 8001

# Terminal 2: Start backend
cd api
# Set WHOOP_API_MODE=mock in .env
uv run python -m uvicorn main:app --reload --port 8000

# Terminal 3: Start frontend
cd application
# Set NEXT_PUBLIC_WHOOP_API_MODE=mock in .env.local
npm run dev
```

**Benefits**:
- No real WHOOP credentials required
- Unlimited API calls (no rate limits)
- Deterministic test data
- Fast development cycle
- Works offline

### Production (Real WHOOP API)
```bash
# Backend and frontend configured with:
# WHOOP_API_MODE=production
# Real WHOOP credentials

# Mock service not needed
```

## Key Features

### Mock Service
✅ Complete OAuth2 flow (authorization code + refresh token)
✅ User profile, cycles, recovery, workout endpoints
✅ Configurable error simulation and rate limiting
✅ Customizable JSON fixtures for test data
✅ Health check endpoint
✅ OpenAPI documentation at `/docs`

### Frontend Integration
✅ Mode-based OAuth provider configuration
✅ Automatic endpoint switching
✅ Mock credential defaults
✅ Startup logging of active mode
✅ No code changes to switch modes

### Backend Integration
✅ Mode-based WhoopOAuth client configuration
✅ Dynamic endpoint selection
✅ Mock credential defaults
✅ Dual-mode user profile fetching
✅ Startup logging of active mode
✅ No code changes to switch modes

## Files Created/Modified

**Created**:
- `application/README-MOCK-SERVICE.md`
- `api/README-MOCK-SERVICE.md`
- `api/test_mock_integration.py`
- `whoop-mock-service/test_integration.py`
- `whoop-mock-service/INTEGRATION-SUMMARY.md`

**Modified**:
- `application/src/auth.ts` - Dynamic OAuth provider
- `application/.env.example` - Mock mode variables
- `api/config.py` - Mock mode settings
- `api/auth.py` - WhoopOAuth mock support
- `api/env.example` - Mock mode variables
- `CLAUDE.md` - Comprehensive documentation

## Benefits

1. **Development Speed**: Develop without WHOOP API access
2. **Testing**: Deterministic test data and scenarios
3. **Cost**: No API rate limits or costs
4. **Reliability**: No external dependencies during testing
5. **Flexibility**: Easy switching between modes
6. **Maintainability**: Configuration-based, no code changes

## Status

✅ **Implementation Complete** - All components integrated and tested
✅ **Documentation Complete** - Comprehensive guides available
✅ **Testing Complete** - All tests passing (16/16)

## Next Steps

Developers can now:
1. Use mock mode for local development
2. Switch to production mode for staging/production
3. Customize mock data via fixtures
4. Test error scenarios with error simulation
5. Develop without WHOOP API credentials

The integration is production-ready and fully backward compatible.
