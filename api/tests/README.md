# Test Suite Documentation

This directory contains comprehensive tests for the fitness pledge API using testcontainers for database integration testing.

## Test Files

### `test_models_with_seed_data.py`
Tests the database models and their relationships using seeded data:
- Database model construction and validation
- Enum value storage and retrieval
- Decimal precision handling
- Timestamp management
- Foreign key relationships
- Data integrity constraints
- JSON data snapshot storage
- Model serialization

### `test_users_router.py`
Tests the users router endpoints with full authentication and authorization:
- GET `/users/me` - Current user profile
- PUT `/users/me` - Update user profile
- GET `/users` - List all users with pagination and search
- GET `/users/{user_id}` - Get specific user by ID
- Authentication and authorization scenarios
- Request/response schema validation
- Error handling and edge cases

## Test Structure

Both test files use the same pattern:

1. **Testcontainer Setup**: PostgreSQL container for isolated testing
2. **Database Seeding**: Load demo data for realistic test scenarios
3. **Endpoint Testing**: Full HTTP request/response testing
4. **Authentication**: JWT token-based auth testing
5. **Schema Validation**: Pydantic model validation
6. **Error Handling**: Comprehensive error scenario testing

## Running Tests

### Prerequisites
```bash
# Install test dependencies
pip install pytest testcontainers fastapi[all] httpx

# Or using uv (recommended)
uv add --dev pytest testcontainers httpx
```

### Run All Tests
```bash
# From the pledge-rest-api directory
pytest tests/ -v

# Or run specific test file
pytest tests/test_users_router.py -v
```

### Run with Test Runner Script
```bash
# Run user router tests specifically
python run_user_tests.py
```

### Run with Coverage
```bash
pytest tests/ --cov=. --cov-report=html
```

## Test Data

The tests use seeded data from `seeds/demo_data.json`:

- **2 Users**: Alice (with Whoop) and Bob (without Whoop)
- **4 Pledges**: Various fitness activities with different criteria
- **2 Evaluations**: Completed and failed pledge evaluations
- **Realistic Data**: Proper amounts, deadlines, and statuses

## Test Scenarios Covered

### Authentication & Authorization
- ✅ Valid JWT token authentication
- ✅ Invalid/missing token rejection
- ✅ User-specific data access
- ✅ Cross-user data access permissions

### CRUD Operations
- ✅ Create user profiles
- ✅ Read user data (single and list)
- ✅ Update user profiles
- ✅ Delete operations (implicit in status changes)

### Data Validation
- ✅ Request schema validation
- ✅ Response schema validation
- ✅ Business logic validation (unique constraints)
- ✅ Data type validation

### Error Handling
- ✅ 400 Bad Request (validation errors)
- ✅ 401 Unauthorized (auth failures)
- ✅ 404 Not Found (missing resources)
- ✅ 409 Conflict (duplicate data)
- ✅ 500 Internal Server Error (system failures)

### Edge Cases
- ✅ Empty result sets
- ✅ Large pagination requests
- ✅ Invalid input formats
- ✅ Database connection failures

## Test Database

Tests use PostgreSQL testcontainers for:
- **Isolation**: Each test run gets a fresh database
- **Realism**: Tests against actual PostgreSQL, not SQLite
- **Consistency**: Same database engine as production
- **Performance**: Fast container startup and teardown

## Continuous Integration

These tests are designed to run in CI/CD pipelines:
- No external dependencies (except Docker)
- Deterministic results
- Fast execution
- Comprehensive coverage
- Clear failure reporting

## Adding New Tests

When adding new endpoints or features:

1. **Follow the existing pattern** in `test_users_router.py`
2. **Use the same fixtures** for database setup
3. **Test all scenarios**: success, failure, edge cases
4. **Include authentication tests** for protected endpoints
5. **Validate response schemas** match API documentation
6. **Test error handling** comprehensively

## Debugging Tests

### Verbose Output
```bash
pytest tests/test_users_router.py -v -s
```

### Debug Specific Test
```bash
pytest tests/test_users_router.py::TestUsersRouter::test_get_current_user_profile_success -v -s
```

### Database Inspection
Add this to any test to inspect database state:
```python
def test_debug_database(self, session):
    users = session.exec(select(User)).all()
    print(f"Users in database: {len(users)}")
    for user in users:
        print(f"User: {user.username} ({user.email})")
```

## Performance Considerations

- Tests run in parallel where possible
- Database containers are reused within test classes
- Seed data is loaded once per test class
- Cleanup is automatic via testcontainer lifecycle

## Troubleshooting

### Common Issues

1. **Docker not running**: Tests require Docker for testcontainers
2. **Port conflicts**: Tests use random ports, but conflicts can occur
3. **Memory issues**: Large test suites may need more Docker memory
4. **Network issues**: Testcontainers need internet access for image pulls

### Solutions

1. **Start Docker Desktop** before running tests
2. **Kill existing containers**: `docker system prune -f`
3. **Increase Docker memory**: Docker Desktop settings
4. **Check network connectivity**: Ensure internet access

## Contributing

When contributing tests:
- Follow the existing naming conventions
- Include docstrings for test methods
- Use descriptive test names
- Group related tests in classes
- Clean up any test data created
