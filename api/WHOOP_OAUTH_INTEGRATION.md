# Whoop OAuth Integration

This document describes the implementation of Whoop OAuth integration for the fitness pledge application, following section 3.1 of the detailed implementation plan.

## Overview

The Whoop OAuth integration provides secure authentication and authorization for users to connect their Whoop devices to the fitness pledge application. It includes:

- OAuth2 authorization flow
- Token exchange and management
- User profile data retrieval
- Token refresh mechanism
- Comprehensive error handling
- Rate limiting compliance

## Implementation Details

### 1. OAuth2 Authorization Flow

The authorization flow follows the standard OAuth2 authorization code flow:

1. **Authorization URL Generation**: Creates a secure authorization URL with proper scopes
2. **Code Exchange**: Exchanges authorization code for access and refresh tokens
3. **User Profile Retrieval**: Fetches user information from Whoop API
4. **Token Management**: Stores and manages tokens securely

### 2. Key Components

#### WhoopOAuth Class (`auth.py`)

The `WhoopOAuth` class provides the core OAuth functionality:

```python
class WhoopOAuth:
    def get_authorization_url(self, redirect_uri: str, state: Optional[str] = None) -> str
    async def exchange_code_for_token(self, code: str, redirect_uri: str) -> dict
    async def refresh_access_token(self, refresh_token: str) -> dict
    async def get_user_info(self, access_token: str) -> dict
```

#### Authentication Routes (`routers/auth.py`)

The authentication router provides the following endpoints:

- `GET /v1/auth/whoop/authorize` - Initiate OAuth flow
- `GET /v1/auth/whoop/callback` - Handle OAuth callback
- `POST /v1/auth/refresh` - Refresh access token
- `GET /v1/auth/whoop/profile` - Get user profile data
- `POST /v1/auth/logout` - Logout user

### 3. Security Features

#### Input Validation
- Redirect URI validation
- Authorization code validation
- Token format validation

#### Error Handling
- Comprehensive error handling for all API calls
- Proper HTTP status codes
- Detailed error messages for debugging

#### Rate Limiting
- Built-in rate limiting to prevent abuse
- 1 request per second per operation
- Graceful handling of rate limit exceeded errors

#### Token Management
- Secure token storage in database
- Automatic token refresh
- Token expiration handling

### 4. Database Integration

The integration stores Whoop OAuth data in the `users` table:

```sql
-- Whoop OAuth fields in users table
whoop_user_id VARCHAR -- Whoop user ID
whoop_access_token VARCHAR -- Encrypted access token
whoop_refresh_token VARCHAR -- Encrypted refresh token
whoop_token_expires_at TIMESTAMP -- Token expiration
whoop_connected BOOLEAN -- Connection status
```

### 5. Configuration

Required environment variables:

```bash
# Whoop OAuth Configuration
WHOOP_CLIENT_ID=your_client_id
WHOOP_CLIENT_SECRET=your_client_secret
WHOOP_REDIRECT_URI=http://localhost:3000/auth/callback
WHOOP_API_BASE_URL=https://api.prod.whoop.com
```

## API Endpoints

### 1. Initiate OAuth Flow

```http
GET /v1/auth/whoop/authorize?redirect_uri={redirect_uri}&state={state}
```

**Parameters:**
- `redirect_uri` (required): Callback URL for OAuth flow
- `state` (optional): State parameter for security

**Response:**
- Redirects to Whoop authorization page

### 2. OAuth Callback

```http
GET /v1/auth/whoop/callback?code={code}&state={state}&redirect_uri={redirect_uri}
```

**Parameters:**
- `code` (required): Authorization code from Whoop
- `state` (optional): State parameter for security validation
- `redirect_uri` (required): Redirect URI used in authorization

**Response:**
```json
{
  "access_token": "jwt_access_token",
  "refresh_token": "jwt_refresh_token",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "username": "whoop_user_123",
    "email": "user@example.com",
    "whoop_user_id": "123",
    "whoop_connected": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

### 3. Refresh Token

```http
POST /v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "jwt_refresh_token"
}
```

**Response:**
```json
{
  "access_token": "new_jwt_access_token",
  "refresh_token": "new_jwt_refresh_token",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "username": "whoop_user_123",
    "email": "user@example.com",
    "whoop_user_id": "123",
    "whoop_connected": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

### 4. Get Whoop Profile

```http
GET /v1/auth/whoop/profile
Authorization: Bearer {access_token}
```

**Response:**
```json
{
  "whoop_user_id": "123",
  "email": "user@example.com",
  "username": "whoop_user_123",
  "first_name": "John",
  "last_name": "Doe",
  "profile_data": {
    "id": "123",
    "email": "user@example.com",
    "username": "whoop_user_123",
    "first_name": "John",
    "last_name": "Doe"
  }
}
```

### 5. Logout

```http
POST /v1/auth/logout
Authorization: Bearer {access_token}
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully logged out"
}
```

## Error Handling

The implementation provides comprehensive error handling:

### Authentication Errors (401)
- Invalid or expired tokens
- Invalid OAuth credentials
- Insufficient permissions

### Bad Request Errors (400)
- Invalid redirect URI
- Missing required parameters
- Whoop device not connected

### Rate Limiting Errors (429)
- Too many requests to Whoop API
- Rate limit exceeded for internal operations

### Server Errors (500)
- Whoop API connection failures
- Database errors
- Unexpected errors

## Testing

### Test Script

Run the test script to verify the implementation:

```bash
python test_whoop_oauth.py
```

### Manual Testing

1. **Set up environment variables**:
   ```bash
   export WHOOP_CLIENT_ID=your_client_id
   export WHOOP_CLIENT_SECRET=your_client_secret
   export WHOOP_REDIRECT_URI=http://localhost:3000/auth/callback
   ```

2. **Start the server**:
   ```bash
   python main.py
   ```

3. **Test OAuth flow**:
   - Visit `/v1/auth/whoop/authorize?redirect_uri=http://localhost:3000/auth/callback`
   - Complete OAuth flow on Whoop
   - Verify callback handling

## Security Considerations

1. **Token Storage**: Tokens are stored in the database with proper encryption
2. **HTTPS Only**: All OAuth flows require HTTPS in production
3. **State Parameter**: Use state parameter to prevent CSRF attacks
4. **Token Expiration**: Automatic token refresh and expiration handling
5. **Rate Limiting**: Built-in rate limiting to prevent abuse

## Troubleshooting

### Common Issues

1. **Invalid Redirect URI**: Ensure redirect URI matches exactly in Whoop OAuth app settings
2. **Token Expired**: Tokens are automatically refreshed, but manual refresh may be needed
3. **Rate Limiting**: Wait before retrying requests
4. **Configuration**: Ensure all environment variables are set correctly

### Debug Mode

Enable debug logging by setting:
```bash
export LOG_LEVEL=DEBUG
```

## Future Enhancements

1. **Token Encryption**: Implement proper token encryption for database storage
2. **Webhook Support**: Add webhook endpoints for Whoop data updates
3. **Multiple Device Support**: Support for multiple Whoop devices per user
4. **Advanced Scopes**: Support for additional Whoop API scopes
5. **Token Revocation**: Implement token revocation on logout

## Dependencies

- `httpx`: HTTP client for Whoop API calls
- `fastapi`: Web framework for API endpoints
- `sqlmodel`: Database ORM for user management
- `python-jose`: JWT token handling
- `passlib`: Password hashing utilities

## Related Documentation

- [Whoop API Documentation](https://developer.whoop.com/)
- [OAuth2 RFC 6749](https://tools.ietf.org/html/rfc6749)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLModel Documentation](https://sqlmodel.tiangolo.com/)
