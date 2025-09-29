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
pledge-rest-api/
├── main.py                 # Main FastAPI application
├── config.py              # Configuration management
├── database.py            # Database connection and session management
├── auth.py               # Authentication and authorization
├── exceptions.py         # Custom exceptions and error handling
├── middleware.py         # Custom middleware (CORS, security, logging, rate limiting)
├── schemas.py           # Pydantic schemas for request/response models
├── start.py             # Startup script
├── routers/             # API route handlers
│   ├── __init__.py
│   ├── auth.py         # Authentication routes
│   ├── users.py       # User management routes
│   ├── pledges.py     # Pledge management routes
│   ├── evaluation.py  # Evaluation engine routes
│   └── whoop.py      # Whoop integration routes
├── db/                  # Database models
│   ├── __init__.py
│   └── models.py       # SQLModel database models
├── tests/              # Test files
├── seeds/              # Database seeding scripts
├── atlas/              # Database migrations
├── pyproject.toml      # Project dependencies
└── env.example         # Environment variables example
```

## Installation

1. **Install dependencies**:
   ```bash
   pip install -e .
   ```

2. **Set up environment variables**:
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Set up database**:
   ```bash
   # Create PostgreSQL database
   createdb pledge_db
   
   # Run migrations (if using Atlas)
   atlas migrate apply --url "postgresql://user:password@localhost:5432/pledge_db"
   ```

4. **Start the server**:
   ```bash
   python start.py
   # or
   uvicorn main:app --reload
   ```

## Configuration

The application uses Pydantic settings for configuration management. Key configuration options:

### Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `SECRET_KEY`: JWT secret key
- `WHOOP_CLIENT_ID`: Whoop OAuth client ID
- `WHOOP_CLIENT_SECRET`: Whoop OAuth client secret
- `CORS_ORIGINS`: Allowed CORS origins
- `RATE_LIMIT_REQUESTS`: Rate limit requests per minute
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
- `POST /v1/pledges` - Create new pledge
- `GET /v1/pledges/{pledge_id}` - Get pledge by ID
- `PUT /v1/pledges/{pledge_id}` - Update pledge
- `DELETE /v1/pledges/{pledge_id}` - Cancel pledge

### Evaluation Engine
- `GET /v1/evaluation/active-pledges` - Get active pledges for evaluation
- `POST /v1/evaluation/pledge/{pledge_id}/result` - Submit evaluation result

### Whoop Integration
- `POST /v1/whoop/sync` - Sync user data from Whoop
- `GET /v1/whoop/data` - Get user's Whoop data

### System
- `GET /health` - Health check endpoint
- `GET /` - Root endpoint

## Development

### Running in Development Mode

```bash
# Install dependencies
pip install -e .

# Set up environment
cp env.example .env
# Edit .env with your settings

# Start with auto-reload
python start.py
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=.

# Run specific test file
pytest tests/test_models_with_seed_data.py
```

### Database Seeding

```bash
# Seed demo data
python -m seeds.seed_demo
```

## Production Deployment

### Environment Setup

1. **Set production environment variables**:
   ```bash
   export ENVIRONMENT=production
   export DEBUG=false
   export SECRET_KEY=your-secure-secret-key
   export DATABASE_URL=postgresql://user:password@host:port/db
   ```

2. **Configure reverse proxy** (nginx example):
   ```nginx
   location / {
       proxy_pass http://localhost:8000;
       proxy_set_header Host $host;
       proxy_set_header X-Real-IP $remote_addr;
   }
   ```

3. **Use production WSGI server**:
   ```bash
   gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

### Security Considerations

- Use strong, unique secret keys
- Configure proper CORS origins
- Set up SSL/TLS termination
- Use environment-specific database credentials
- Monitor and log security events
- Regular security updates

## API Documentation

Once the server is running, you can access:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

## Monitoring and Logging

The application includes comprehensive logging with structured JSON output:

- **Request/Response Logging**: All API requests and responses
- **Error Logging**: Detailed error information with stack traces
- **Performance Logging**: Request processing times
- **Security Logging**: Authentication and authorization events

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.