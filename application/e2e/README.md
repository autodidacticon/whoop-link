# End-to-End Testing with Playwright

This directory contains E2E tests for the Wellness Pledge application using Playwright.

## Overview

The E2E test suite covers three main workflows:

1. **Authentication Flow** (`auth.spec.ts`)
   - WHOOP OAuth sign-in
   - Session persistence
   - Sign-out functionality
   - Protected routes

2. **Pledge Creation** (`pledge-creation.spec.ts`)
   - Form validation
   - Creating pledges with different evaluation criteria
   - Success confirmation
   - Error handling

3. **Pledge Evaluation** (`pledge-evaluation.spec.ts`)
   - Viewing pledges with different statuses
   - Filtering and sorting
   - Pledge details display
   - Status transitions

## Setup

### Prerequisites

1. **PostgreSQL Database**: Running on `localhost:5432`
2. **WHOOP Mock Service**: Running on `localhost:8001`
3. **Backend API**: Running on `localhost:8000`
4. **Frontend Application**: Running on `localhost:3000`

### Install Dependencies

```bash
npm install
```

### Configuration

The tests use environment variables from `.env.test`:

```bash
# Frontend URL
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/v1

# WHOOP Mock Service
NEXT_PUBLIC_WHOOP_API_MODE=mock
NEXT_PUBLIC_WHOOP_MOCK_URL=http://localhost:8001

# NextAuth
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=test_secret_for_e2e_testing_only

# WHOOP Credentials (match mock service)
WHOOP_CLIENT_ID=mock_client_id
WHOOP_CLIENT_SECRET=mock_client_secret
```

## Running Tests

### Automatic Server Startup

Playwright is configured to automatically start all required services before running tests:

```bash
npm run test:e2e
```

This will:
1. Start WHOOP mock service on port 8001
2. Start backend API on port 8000
3. Start frontend on port 3000
4. Run all E2E tests
5. Shut down services after tests complete

### Manual Server Management

If you prefer to run services manually:

```bash
# Terminal 1: Start WHOOP mock service
cd ../whoop-mock-service
uv run uvicorn app.main:app --host 0.0.0.0 --port 8001

# Terminal 2: Start backend API
cd ../api
uv run python -m uvicorn main:app --host 0.0.0.0 --port 8000

# Terminal 3: Start frontend
npm run dev

# Terminal 4: Run tests (with existing servers)
npm run test:e2e
```

### Test Commands

```bash
# Run all tests
npm run test:e2e

# Run with UI mode (interactive)
npm run test:e2e:ui

# Run in headed mode (see browser)
npm run test:e2e:headed

# Debug mode (step through tests)
npm run test:e2e:debug

# Run specific test file
npx playwright test auth.spec.ts

# Run tests in a specific browser
npx playwright test --project=chromium
```

## Test Structure

### Fixtures

- **`fixtures/auth.ts`**: Authentication helpers
  - `authenticateUser()`: Complete OAuth flow
  - `isAuthenticated()`: Check auth status
  - `signOut()`: Sign out current user
  - `getSessionToken()`: Get session token

- **`fixtures/mock-data.ts`**: Test data configurations
  - `MOCK_USER`: Test user data
  - `MOCK_PLEDGE_DATA`: Pledge test cases
  - `generateValidDeadline()`: Create valid deadlines
  - `formatDeadlineForForm()`: Format for form inputs

### Test Files

- **`auth.spec.ts`**: 6 tests covering authentication
- **`pledge-creation.spec.ts`**: 10 tests covering pledge creation
- **`pledge-evaluation.spec.ts`**: 10 tests covering evaluation

Total: 26 E2E tests

## WHOOP Mock Service Integration

All tests use the WHOOP mock service for deterministic OAuth flows and API responses.

### Mock OAuth Flow

1. User clicks "Sign in with WHOOP"
2. Redirects to mock authorization endpoint
3. Mock service auto-approves (no user interaction needed)
4. Redirects back with authorization code
5. Token exchange completes automatically

### Mock Data

The mock service provides:
- Consistent user profiles
- Deterministic fitness data (cycles, recovery, workouts)
- Configurable responses via JSON fixtures

## Debugging Tests

### Using Playwright Inspector

```bash
npm run test:e2e:debug
```

This opens the Playwright Inspector where you can:
- Step through test actions
- Inspect page state
- View network requests
- Modify selectors

### Using UI Mode

```bash
npm run test:e2e:ui
```

Interactive mode with:
- Test execution timeline
- DOM snapshots at each step
- Network activity
- Console logs

### Screenshots and Videos

Failed tests automatically capture:
- Screenshots: `test-results/*/test-failed-*.png`
- Videos: `test-results/*/video.webm`
- Traces: `test-results/*/trace.zip`

View traces with:
```bash
npx playwright show-trace test-results/*/trace.zip
```

## CI/CD Integration

Tests are configured for CI environments:

```yaml
# Example GitHub Actions workflow
- name: Run E2E tests
  run: npm run test:e2e
  env:
    CI: true
```

In CI:
- Tests retry automatically on failure (2 retries)
- Uses headless mode
- Generates HTML report
- Forbids `test.only` to prevent accidentally skipped tests

## Troubleshooting

### Ports Already in Use

If services fail to start, check for existing processes:

```bash
# Check what's using port 3000, 8000, or 8001
lsof -i :3000
lsof -i :8000
lsof -i :8001

# Kill processes if needed
kill -9 <PID>
```

### Database Connection Issues

Ensure PostgreSQL is running:

```bash
docker ps | grep wp_postgres

# Start if needed
docker start wp_postgres
```

### Authentication Failures

Verify environment variables:
- `.env.test` exists and is properly configured
- `WHOOP_CLIENT_ID` and `WHOOP_CLIENT_SECRET` match mock service
- `NEXT_PUBLIC_WHOOP_API_MODE` is set to `mock`

### Test Timeouts

Increase timeout in `playwright.config.ts` if tests fail due to slow startup:

```typescript
webServer: {
  timeout: 180000, // 3 minutes
}
```

## Best Practices

1. **Test Isolation**: Each test should be independent
2. **Clean State**: Use `beforeEach` for authentication
3. **Explicit Waits**: Use `waitForLoadState` instead of arbitrary timeouts
4. **Meaningful Selectors**: Prefer data-testid or accessible roles
5. **Error Messages**: Use descriptive expect messages
6. **Mock Data**: Use shared fixtures for consistency

## Writing New Tests

### Template

```typescript
import { test, expect } from '@playwright/test';

test.describe('Feature Name', () => {
  test.beforeEach(async ({ page }) => {
    // Setup (e.g., authenticate)
  });

  test('should do something specific', async ({ page }) => {
    // Arrange
    await page.goto('/some-page');

    // Act
    await page.locator('button').click();

    // Assert
    await expect(page.locator('.result')).toBeVisible();
  });
});
```

### Tips

- Use `page.locator()` for finding elements
- Chain locators for specificity: `page.locator('form').locator('button')`
- Use `waitForLoadState('networkidle')` after navigation
- Leverage auto-waiting: most actions wait automatically
- Use soft assertions for multiple checks: `expect.soft()`

## Resources

- [Playwright Documentation](https://playwright.dev)
- [Playwright Best Practices](https://playwright.dev/docs/best-practices)
- [Debugging Tests](https://playwright.dev/docs/debug)
- [CI/CD Integration](https://playwright.dev/docs/ci)
