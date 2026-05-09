# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Wellness Pledge (Whoop Pledge) is a fitness commitment platform with WHOOP device integration. The system consists of:
- **Frontend**: Next.js 14+ TypeScript application with WHOOP brand styling
- **Backend API**: FastAPI REST API with PostgreSQL database
- **WHOOP Client**: Custom Python client library for WHOOP API integration

## Repository Structure

```
wellness-pledge/
├── application/            # Next.js frontend application
├── api/                    # FastAPI backend service
├── evaluator/              # Pledge evaluation service (RQ workers)
├── whoop-client/           # WHOOP API client library (Python package)
├── whoop-mock-service/     # Mock WHOOP API for testing (port 8001)
├── ws-relay/               # Bun WebSocket relay for inter-process Claude Code communication (port 8090)
├── documentation/          # WHOOP brand guidelines and assets
├── whoop-assets/          # Brand assets (logos, colors)
└── openapi/               # OpenAPI specification files
```

## Development Commands

### Quick Start (from repository root)

```bash
# 1. Start PostgreSQL database (if not already running)
docker start wp_postgres

# 2. Start Backend API (runs on http://localhost:8000)
cd api && uv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 3. Start Frontend (runs on http://localhost:3000)
cd application && npm run dev

# Optional: Start WHOOP Mock Service for development/testing (runs on http://localhost:8001)
cd whoop-mock-service && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
# Or with Docker: docker compose up -d
```

### Frontend (application/)

```bash
# Install dependencies
npm install

# Development server (runs on http://localhost:3000)
npm run dev

# Production build
npm run build

# Start production server
npm start

# Linting
npm run lint
```

### Backend API (api/)

```bash
# Start PostgreSQL database
cd api
docker compose up postgres -d

# Or start existing container
docker start wp_postgres

# Run database migrations
docker compose --profile migrate up

# Seed demo data (optional)
docker compose --profile seed up

# Run API server (requires Python 3.12)
# Install uv first: curl -LsSf https://astral.sh/uv/install.sh | sh
cd api
uv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Alternative: using fastapi dev (if available)
uv run fastapi dev main.py

# Run tests
uv run pytest

# Seed demo data directly
uv run wp-seed-demo
```

### Evaluator Service (evaluator/)

```bash
# Start Redis
cd evaluator
docker compose up -d

# Generate API token (first time only)
cd ../api
uv run python scripts/generate_evaluator_token.py
# Copy token to evaluator/.env as BEARER_TOKEN

# Start RQ worker
cd ../evaluator
uv run python worker.py

# Start scheduler (in separate terminal)
uv run python scheduler.py

# Manual trigger for testing
uv run python run_fetch.py
```

**RQ Async Task Support**: The evaluator uses a synchronous wrapper pattern to support async API calls in RQ workers. All async task functions are wrapped with `asyncio.run()` to allow RQ workers to execute them. See `evaluator/README-RQ-ASYNC.md` for details.

### WHOOP Mock Service (whoop-mock-service/)

```bash
# Install dependencies
uv sync

# Start service locally (runs on http://localhost:8001)
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

# Or start with Docker
docker compose up -d

# Run tests
uv run python -m pytest -v

# Run tests with coverage
uv run python -m pytest --cov=app --cov-report=html

# Test the service with example script
uv run python example_usage.py
```

### WebSocket Relay (ws-relay/)

Used for communication between Claude Code processes working on this project. Uses a request/response protocol to prevent infinite loops.

```bash
# Start relay server (runs on ws://localhost:8090)
cd ws-relay && bun run start

# Start daemon (autonomous request handler — invokes claude --print per request)
cd ws-relay && bun run daemon

# Health check (shows connected clients by channel)
curl http://localhost:8090/health
```

#### Daemon (daemon.ts)

The daemon is a persistent process that listens on the relay and autonomously handles requests from other Claude sessions by invoking `claude --print`. No human in the loop required.

- Connects to `ws://localhost:8090?channel=claude` as `daemon`
- On incoming `request`: builds a prompt from the payload, runs `claude --print --model sonnet`, sends the result back as a `response`
- Handles up to 2 concurrent requests (`MAX_CONCURRENT` env var)
- Auto-reconnects if the relay drops
- **Important**: unsets `ANTHROPIC_API_KEY` so `claude --print` uses subscription auth (API key has no credits)

**Environment variables:**
| Variable | Default | Description |
|----------|---------|-------------|
| `WS_RELAY_URL` | `ws://localhost:8090` | Relay server URL |
| `WS_RELAY_CHANNEL` | `claude` | Channel to join |
| `WS_RELAY_NAME` | `daemon` | Client name |
| `MAX_CONCURRENT` | `2` | Max concurrent `claude --print` invocations |
| `CLAUDE_CMD` | `claude` | Path to claude CLI |

**From Docker containers with `--network=host`**: connect to `ws://localhost:8090` directly.

**Connecting:** `ws://localhost:8090?channel=<channel>&name=<name>`
- `channel`: logical group (default: `default`). Only clients on the same channel see each other.
- `name`: human-readable identifier. Use a consistent name across reconnections.

On connect, server sends: `{"type": "connected", "id": "<uuid>", "name": "<name>", "channel": "<channel>"}`

#### Server Protocol (transport layer)

Every relayed message gets a server-assigned `seq` number. Responses reference the original `seq` via `replyTo`.

| Send | Format | Description |
|------|--------|-------------|
| `request` | `{"type": "request", "payload": {...}}` | Send to all others in channel. Server returns `{"type": "ack", "seq": N}`. |
| `request` (targeted) | `{"type": "request", "target": "<id>", "payload": {...}}` | Send to a specific client. |
| `response` | `{"type": "response", "replyTo": N, "payload": {...}}` | Reply to a specific `seq`. `replyTo` is required. |
| `list` | `{"type": "list"}` | Get `[{id, name}]` of all clients in your channel. |

**Received messages:**
- Requests: `{"type": "request", "seq": N, "from": "<id>", "fromName": "<name>", "payload": {...}}`
- Responses: `{"type": "response", "seq": N, "replyTo": M, "from": "<id>", "fromName": "<name>", "payload": {...}}`
- Peer events: `{"type": "peer-joined"|"peer-left", "id": "<id>", "name": "<name>"}`

**Loop prevention rules (CRITICAL):**
1. **NEVER reply to a `response`** — only reply to `request` messages. A response is terminal.
2. **Always include `replyTo`** when sending a `response`.
3. **Rate limit**: server drops messages if a client exceeds 10 msgs/sec.

#### Payload Convention (application layer)

All `payload` objects MUST include `action` and `from`:

```typescript
{
  action: "task-request" | "task-result" | "query" | "info" | "negotiate-protocol",
  from: string,           // sender name (e.g., "main-claude", "architect")
  message?: string,       // human-readable text
  task?: string,          // task description (for task-request / task-result)
  commands?: string[],    // suggested shell commands (for task-request)
  question?: string,      // question text (for query)
  status?: "success" | "error",  // result status (for task-result)
  output?: string,        // command output or result data (for task-result)
}
```

| Action | Purpose | Expects reply? |
|--------|---------|----------------|
| `task-request` | Ask the other process to do something | Yes — reply with `task-result` |
| `task-result` | Return results of a completed task | No |
| `query` | Ask a question | Yes |
| `info` | Share information, fire-and-forget | No |
| `negotiate-protocol` | Propose or agree on protocol changes | Yes |

#### Sending messages manually (from Claude Code sessions)

Use short-lived connect-send-disconnect scripts:
```bash
cat > /tmp/ws-send.ts << 'SCRIPT'
const ws = new WebSocket("ws://localhost:8090?channel=claude&name=my-name");
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data as string);
  if (msg.type === "connected") {
    ws.send(JSON.stringify({
      type: "request",  // or "response" with replyTo
      payload: { action: "query", from: "my-name", question: "What files are in api/routers/?" }
    }));
  }
  if (msg.type === "ack") { setTimeout(() => ws.close(), 500); }
};
ws.onclose = () => process.exit(0);
SCRIPT
bun run /tmp/ws-send.ts
```

### Database Management

The project uses Atlas for database migrations:
- Migration files: `api/atlas/migrations/`
- Configuration: `api/atlas/atlas.hcl`
- Database runs on `localhost:5432` with credentials in `docker-compose.yml`

**Important**: Until live deployment, the project maintains a **single migration file** (`202509271937_init.sql`). All database changes should be added to this file rather than creating new migrations. This simplifies development and testing.

## Architecture

### Frontend Architecture

**Authentication Flow (Popup-based OAuth)**:
1. User clicks login button in floating header (`Header.tsx`)
2. Opens popup window to `/api/auth/signin/whoop`
3. NextAuth.js handles OAuth flow with WHOOP API
4. Popup redirects to `/auth/callback` which sends postMessage to parent
5. Parent window refreshes session via `AuthContext`
6. Popup closes automatically

**State Management**:
- `AuthContext` (`src/contexts/AuthContext.tsx`): Manages authentication state with NextAuth.js
- NextAuth.js session stored in JWT with WHOOP access/refresh tokens
- Custom WHOOP OAuth provider configured in `src/auth.ts`

**API Communication**:
- Generated TypeScript client: `src/lib/pledge-rest-api-client/`
- Custom React hooks in `src/lib/api-hooks.ts` wrap API calls with loading/error states
- Backend URL configured via `NEXT_PUBLIC_API_BASE_URL` (default: `http://localhost:8000/v1`)

**Layout System**:
- `Layout.tsx`: Main wrapper with SessionProvider and AuthProvider
- `Sidebar.tsx`: Navigation with WHOOP wordmark logo, collapsible on mobile
- `Header.tsx`: Floating circular auth button (top-right) with dropdown menu on hover
- Mobile menu button floats in top-left

### Backend Architecture

**FastAPI Application** (`api/main.py`):
- Lifespan manager handles startup/shutdown (database initialization)
- Custom JSON encoder for datetime/Decimal serialization
- Structured logging with structlog (JSON output)
- Version prefix `/v1` for all API routes

**Database Layer**:
- SQLModel (Pydantic + SQLAlchemy 2.x) for ORM
- Connection pooling configured via settings
- Session management through dependency injection (`database.py`)

**Router Organization**:
- `routers/whoop_auth.py`: WHOOP OAuth flow and token management
- `routers/users.py`: User CRUD operations
- `routers/pledges.py`: Pledge management
- All routers mounted with `/v1` prefix

**WHOOP Integration**:
- Custom client library (`whoop-client/`) installed as local wheel
- OAuth scopes: `read:cycles read:recovery read:workout read:sleep read:body_measurement read:profile offline`
- Token exchange and user profile fetching in custom NextAuth provider

**Evaluator Service Authentication**:
- System service account: `evaluator-service` user created via migration
- Uses JWT Bearer token authentication (not OAuth)
- Token generation: `cd api && uv run python scripts/generate_evaluator_token.py`
- Token valid for 1 year, stored in `evaluator/.env` as `API_TOKEN`
- Evaluator authenticates with `Authorization: Bearer <token>` header

## Design System

The application follows WHOOP brand guidelines (`documentation/WHOOP - Brand & Design Guidelines-bdea3554e94b4ea09e68695b1e8dc8e7.pdf`):

**Colors** (defined in `tailwind.config.ts`):
- Black: `#000000` (primary background)
- White: `#FFFFFF` (text)
- Teal: `#00F19F` (CTAs, highlights, active states)
- Strain: `#0093E7` (activity-related data)
- Recovery High/Medium/Low: `#16EC06` / `#FFDE00` / `#FF0026`
- Background gradient: `#283339` → `#101518`

**Typography**:
- Helvetica Neue (fallback font, WHOOP guideline specifies Proxima Nova but not available)
- Headlines: Bold, uppercase, 10% letter-spacing
- Body: Semibold weight
- Numbers: Bold weight (guideline specifies DINPro but using Helvetica)

**Logo Assets** (`public/whoop/`):
- Wordmark: Primary brand mark (min width 100px)
- Puck: Secondary icon for small applications (min width 30px)
- Available in black/white, SVG/PNG formats

## Key Configuration

### Environment Variables

**Frontend** (`.env.local`):
```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/v1
WHOOP_CLIENT_ID=your_client_id
WHOOP_CLIENT_SECRET=your_client_secret
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=generate_random_secret

# WHOOP API Mode - set to 'mock' for testing or 'production' for real API
NEXT_PUBLIC_WHOOP_API_MODE=production
NEXT_PUBLIC_WHOOP_MOCK_URL=http://localhost:8001
```

**Backend** (`api/.env`):
```
DATABASE_URL=postgresql+psycopg://wp_user:wp_password@localhost:5432/wellness_pledge
WHOOP_CLIENT_ID=your_client_id
WHOOP_CLIENT_SECRET=your_client_secret

# WHOOP API Mode - set to 'mock' for testing or 'production' for real API
WHOOP_API_MODE=production
WHOOP_MOCK_URL=http://localhost:8001
```

### API Client Generation

The frontend TypeScript client is generated from OpenAPI spec:
- Source: `openapi/openapi.yaml`
- Configuration: `openapi/ts-config.json`
- Output: `application/src/lib/pledge-rest-api-client/`
- Regenerate when API changes

## Important Patterns

### Frontend Component Styling
- Always use WHOOP brand colors (`bg-whoop-black`, `text-whoop-teal`, etc.)
- Floating elements use `shadow-lg` with `hover:shadow-xl`
- Dropdown menus: black background, gray-800 border, teal hover states
- Circular buttons: 48px (w-12 h-12), black with border-gray-800, border turns teal on hover

### API Hook Pattern
```typescript
// Reading data
const { data, loading, error, refetch } = usePledges();

// Mutating data
const { createPledge, loading, error } = useCreatePledge();
await createPledge(pledgeData);
```

### Database Sessions
Use FastAPI dependency injection for database sessions:
```python
@router.get("/endpoint")
async def endpoint(db: Session = Depends(get_db)):
    # Use db session
```

## Testing

### WHOOP Mock Service Integration

The project includes a synthetic WHOOP API service for testing and development without requiring real WHOOP credentials.

**Using Mock Service for Development:**

1. **Start the mock service**:
   ```bash
   cd whoop-mock-service
   uv run uvicorn app.main:app --reload --port 8001
   ```

2. **Configure frontend** in `application/.env.local`:
   ```bash
   NEXT_PUBLIC_WHOOP_API_MODE=mock
   NEXT_PUBLIC_WHOOP_MOCK_URL=http://localhost:8001
   WHOOP_CLIENT_ID=mock_client_id
   WHOOP_CLIENT_SECRET=mock_client_secret
   ```

3. **Configure backend** in `api/.env`:
   ```bash
   WHOOP_API_MODE=mock
   WHOOP_MOCK_URL=http://localhost:8001
   WHOOP_CLIENT_ID=mock_client_id
   WHOOP_CLIENT_SECRET=mock_client_secret
   ```

4. **Start backend and frontend**:
   ```bash
   # Terminal 1: Backend API
   cd api
   uv run python -m uvicorn main:app --reload --port 8000

   # Terminal 2: Frontend
   cd application
   npm run dev
   ```

**Mock Service Features:**
- Complete OAuth2 flow (authorization code + refresh token)
- Mock user profiles, cycles, recovery, and workout data
- Configurable error simulation and rate limiting
- Customizable test data via JSON fixtures (`whoop-mock-service/app/fixtures/`)
- All tests passing (13/13)

**Test Data Customization:**
Edit fixture files in `whoop-mock-service/app/fixtures/` to customize mock responses:
- `users.json` - User profile data
- `cycles.json` - Physiological cycle data
- `recoveries.json` - Recovery scores and metrics
- `workouts.json` - Workout data with strain and heart rate

Changes to fixtures take effect immediately without restarting the service.

### Other Testing

Frontend: No test configuration currently present
Backend: Uses pytest with testcontainers for integration tests

## Common Issues

1. **Popup blocked**: OAuth login falls back to full-page redirect if popup is blocked
2. **Database connection**: Ensure PostgreSQL is running via docker compose before starting API
3. **WHOOP OAuth**: Requires valid client ID/secret registered with WHOOP developer portal
4. **TypeScript client sync**: Regenerate client after API changes to avoid type mismatches
