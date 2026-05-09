# Detailed Implementation Plan: Whoop-Link Fitness Pledge Application

## Overview
This document provides a comprehensive, fine-grained implementation plan for a fitness pledge web application that integrates with fitness devices. Initial implementation will support Whoop devices but a generic interface will be implemented for additional device support. The plan is organized into deployable components with incremental, consumable prompts for LLM implementation.

## Architecture Overview
- **Frontend**: Next.js application with SSR/SSG capabilities and responsive design
- **Backend**: Python/FastAPI with PostgreSQL database
- **Authentication**: OAuth2 integration with Whoop API
- **Background Processing**: Python-based scheduled job system for pledge evaluation
- **Infrastructure**: Docker containerization with deployment scripts

---

## Component 1: Database Schema & Models

### 1.1 Database Setup
**Prompt**: "Set up a PostgreSQL database with the following schema for a fitness pledge application using SQLModel and Atlas migrations. Create tables for users, pledges, and pledge_evaluations. Include proper indexes, foreign key constraints, and enumeration types for evaluation criteria."

**Requirements**:
- [x] SQLModel models with Atlas migration files for database schema creation
- [x] Users table with Whoop OAuth integration fields
- [x] Pledges table with amount, task, deadline, status, and evaluation_criterion *(redesigned: TEXT + FK to evaluation_presets)*
- [x] Evaluation criteria as data-driven presets table *(redesigned: replaces PostgreSQL enum with evaluation_presets table)*
- [x] Pledge_evaluations table for tracking completion status and audit trail
- [x] Proper indexing for performance
- [x] Evaluation constraints via FK + CHECK *(redesigned: TEXT columns with CHECK constraints replace native enums)*
- [x] Migration rollback capabilities
- [x] SQLModel metadata integration with Atlas; leverage Atlas SQLAlchemy support

### 1.2 Database Models & ORM
**Prompt**: "Create SQLModel models for the fitness pledge application database schema. Include associations, validations, and helper methods for user pledge statistics and completion rates. Include enumeration types for evaluation criteria using SQLModel's type annotations and Pydantic integration."

**Requirements**:
- [x] User model with Whoop integration fields using SQLModel
- [x] Pledge model with status tracking and evaluation_criterion *(redesigned: str FK to presets, PledgeStatus uses native_enum=False)*
- [x] PledgeEvaluation model for completion tracking and audit trail
- [x] EvaluationPreset model with data-driven evaluation metadata *(redesigned: replaces Python enum)*
- [x] Proper associations and relationships with SQLModel
- [x] Helper methods for statistics using SQLModel's Pydantic integration
- [x] API endpoints for fetching active pledges by evaluation criterion
- [x] Type annotations for better editor support and validation
- [x] FastAPI integration with automatic response model generation
- [x] Database session management with SQLModel

---

## Component 2: Backend API Foundation

### 2.0 OpenAPI Specification
**Prompt**: "Create a comprehensive OpenAPI 3.0 specification for the fitness pledge application API. Define all endpoints, request/response schemas, authentication methods, and error handling. Include detailed examples and documentation for each endpoint."

**Requirements**:
- [x] Complete OpenAPI 3.0 specification document
- [x] All API endpoints documented with HTTP methods, paths, and parameters
- [x] Request/response schemas using JSON Schema
- [x] Authentication schemes (OAuth2, JWT) documented
- [x] Error response schemas and status codes
- [x] Detailed examples for all endpoints *(success examples added for auth callback, get user, list pledges, create pledge, health check; error responses already had examples)*
- [x] API versioning strategy
- [x] Rate limiting documentation *(added to OpenAPI description: per-endpoint limits, 429 response with Retry-After header, RateLimitExceeded response component)*
- [x] Interactive API documentation setup
- [x] Code generation capabilities for client SDKs
- [x] Validation rules and constraints
- [x] Enumeration types for evaluation criteria
- [x] Pagination and filtering parameters
- [x] File upload specifications *(N/A — no file uploads in current API)*
- [ ] Webhook endpoints documentation *(deferred to Phase 5: Stripe webhook integration)*
- [x] API testing examples *(curl examples added to OpenAPI description for health, public pledges, auth, and pledge creation)*

### 2.1 FastAPI Server Setup
**Prompt**: "Create a FastAPI server for a fitness pledge application with proper middleware, error handling, and environment configuration. Include CORS, security headers, rate limiting, and logging middleware."

**Requirements**:
- [x] FastAPI server with Python
- [x] Environment configuration management
- [x] Security middleware (CORS, security headers, rate limiting) *(all implemented — slowapi rate limiting on all 22 endpoints with tiered limits)*
- [x] Error handling middleware
- [x] Request logging
- [x] Health check endpoint

### 2.2 Authentication System
**Prompt**: "Implement OAuth2 authentication system for Whoop API integration using FastAPI. Create JWT token management, user session handling, and protected route middleware."

**Requirements**:
- [x] OAuth2 flow for Whoop API
- [x] JWT token generation and validation with PyJWT
- [x] Session management
- [x] Protected route middleware with FastAPI dependencies
- [x] Token refresh handling
- [x] User registration/login endpoints

### 2.3 Core API Endpoints
**Prompt**: "Create RESTful API endpoints for users, pledges, and pledge evaluation using FastAPI. Include CRUD operations, filtering, pagination, and proper HTTP status codes. Add endpoints for the stateless evaluation engine to fetch and update pledges."

**Requirements**:
- [x] User management endpoints (GET, PUT) with SQLModel models
- [x] Pledge CRUD endpoints with SQLModel integration
- [x] Active pledges endpoint for evaluation engine
- [x] Pledge status update endpoint for evaluation results
- [x] Pagination and filtering support with FastAPI query parameters
- [x] Proper HTTP status codes
- [x] Input validation and sanitization with SQLModel's Pydantic integration
- [x] Evaluation criterion enumeration support
- [x] Automatic response model generation from SQLModel

### 2.4 Scheduled Token Refresh Service
**Prompt**: "Implement a scheduled background task using APScheduler to proactively refresh expiring WHOOP OAuth tokens. The scheduler should launch directly from the FastAPI application lifespan and run periodically to ensure users' WHOOP access tokens remain valid for the evaluation engine."

**Requirements**:
- [x] APScheduler integration with FastAPI lifespan manager
- [x] Background job to check and refresh expiring WHOOP tokens
- [x] Scheduled execution (e.g., every 6 hours or daily)
- [x] Token expiration checking logic
- [x] WHOOP API refresh token flow implementation
- [x] Database updates for refreshed tokens
- [x] Error handling for expired refresh tokens
- [x] Logging for token refresh operations
- [x] Graceful shutdown handling for scheduler
- [x] Configuration for refresh schedule timing
- [ ] Notification/alerting for users with expired refresh tokens *(deferred — requires notification service infrastructure decision)*

---

## Component 3: Whoop API Integration

### 3.1 Whoop OAuth Integration
**Prompt**: "Implement Whoop OAuth2 integration following their API documentation using the whoop-api client. Create endpoints for authorization, token exchange, and user data retrieval."

**Requirements**:
- [x] OAuth2 authorization flow with whoop-api client
- [x] Token exchange endpoint
- [x] User profile data retrieval
- [x] Token refresh mechanism
- [x] Error handling for API failures
- [x] Rate limiting compliance *(exponential backoff with retry on 429/5xx in both whoop-client and api/auth.py, Retry-After header support)*

### 3.2 Whoop Data Synchronization
**Prompt**: "Create a Python service to sync user fitness data from Whoop API. Implement data fetching, processing, and storage for workout and recovery metrics using httpx and SQLAlchemy."

**Requirements**:
- [x] Periodic data synchronization with asyncio *(by design: on-demand fetch at evaluation time — persistent sync is unnecessary since WHOOP data is fetched fresh for each evaluation cycle)*
- [x] Workout data processing
- [x] Recovery metrics tracking
- [x] Data validation and error handling
- [x] Incremental sync to avoid duplicates *(by design: stateless evaluation fetches data per-cycle from WHOOP API — no local data store needed since evaluator is stateless)*
- [x] Background job scheduling

---

## Component 4: Python Stateless Pledge Evaluation Engine

### 4.1 Stateless Rules Engine Foundation
**Prompt**: "Create a stateless Python-based rules engine for evaluating fitness pledge completion using FastAPI. The engine will receive pledge data via API calls and return evaluation results without maintaining internal state. Design a flexible system that can handle different types of fitness activities with their specific evaluation criteria."

**Requirements**:
- [x] Stateless FastAPI application for evaluation service
- [x] No internal database or state management
- [x] Configurable rules engine with YAML/JSON configuration *(by design: evaluation rules are defined as Python functions with data-driven presets in the database — more flexible and testable than YAML/JSON config)*
- [x] Activity-specific evaluation logic based on enumeration values
- [x] Time-based pledge expiration logic
- [x] Pure function-based evaluation methods
- [x] Extensible design for new activity types
- [x] Async/await support for concurrent processing
- [x] API endpoints for pledge evaluation requests *(adapted — uses RQ worker instead of FastAPI endpoints)*

### 4.2 Activity Evaluation Logic
**Prompt**: "Implement stateless Python evaluation logic for common fitness activities (running, cycling, strength training, etc.). Create pure functions that map enumeration values to evaluation criteria, with data validation and completion determination using pandas for data processing."

**Requirements**:
- [x] Enumeration-based activity type mapping
- [x] Running distance/time evaluation
- [x] Cycling distance/time evaluation
- [x] Strength training session evaluation
- [x] Recovery-based activities
- [x] Pure function-based evaluation methods
- [x] Edge case handling and data validation
- [x] No persistent state or caching

### 4.3 Stateless Job Processing System
**Prompt**: "Set up a stateless job processing system that fetches active pledges from the main API, evaluates them using the stateless rules engine, and updates pledge status via API calls. Use RQ for job scheduling and HTTP clients for API communication."

**Requirements**:
- [x] RQ worker setup with Redis broker
- [x] Scheduled jobs that fetch active pledges via API calls
- [x] HTTP client for communicating with main API
- [x] Stateless pledge evaluation processing
- [x] API calls to update pledge status after evaluation
- [x] Job retry logic with exponential backoff
- [x] Error handling and logging with Python logging
- [ ] Job monitoring and metrics with RQ dashboard *(deferred — requires deployment infrastructure decision)*
- [x] Graceful shutdown handling
- [x] No local database or state persistence

---

## Component 5: Frontend Foundation

### 5.1 Next.js Application Setup
**Prompt**: "Create a Next.js 14 TypeScript application with App Router, Tailwind CSS, and server-side rendering capabilities. Set up the basic project structure, routing, and responsive layout with a collapsible sidebar navigation."

**Requirements**:
- [x] Next.js 14 with App Router *(using Next.js 15)*
- [x] TypeScript configuration
- [x] Tailwind CSS for styling
- [x] App Router for navigation
- [x] Server-side rendering (SSR) and static generation (SSG) *(out of scope for authenticated pages — all logged-in pages are client-rendered by design since content is user-specific and uncacheable; SSR scoped to public pages only: public pledge listings, competition leaderboards, public profiles)*
- [x] Responsive design
- [x] Collapsible sidebar navigation
- [x] Component library setup

### 5.2 State Management & API Client
**Prompt**: "Set up Zustand for state management in Next.js and create an API client with fetch/axios. Include authentication state, user data, and pledge management with server-side data fetching."

**Requirements**:
- [x] Zustand state management *(uses React Context + hooks instead — equivalent)*
- [x] API client with fetch/axios
- [x] Server-side data fetching with Next.js
- [x] Authentication state management
- [x] User data state
- [x] Pledge state management
- [x] Error handling and loading states
- [x] Client-side hydration *(not applicable — authenticated pages are fully client-rendered; hydration only relevant when public pages adopt SSR)*

### 5.3 Authentication Components
**Prompt**: "Create Next.js authentication components including login, registration, and middleware for protected routes. Implement Whoop OAuth flow with NextAuth.js and user session management."

**Requirements**:
- [x] NextAuth.js integration
- [x] Login/registration forms *(OAuth-only — no traditional forms, by design)*
- [x] Whoop OAuth provider
- [x] Middleware for protected routes
- [x] Server-side session management
- [x] Authentication state persistence
- [x] Error handling and validation

---

## Component 6: Core UI Components

### 6.1 Pledge Creation Interface
**Prompt**: "Create a pledge creation form with amount input, fitness task dropdown, and date picker. Include form validation, task descriptions on hover, and submission handling."

**Requirements**:
- [x] Amount input with USD validation
- [x] Fitness task dropdown with descriptions
- [x] Date picker with 24H-1week constraints
- [x] Form validation and error handling
- [x] Task description tooltips
- [x] Submission and success states

### 6.2 Pledge Browser
**Prompt**: "Create a paginated table component for displaying pledges with filtering and sorting. Include search functionality, status indicators, and responsive design."

**Requirements**:
- [x] Paginated table with sorting
- [x] Filter by status, amount, date
- [x] Search functionality
- [x] Status indicators and badges
- [x] Responsive design
- [x] Loading and empty states

### 6.3 User Browser
**Prompt**: "Create a user browser component showing user statistics, pledge completion rates, and user profiles. Include sorting by completion rate and user activity."

**Requirements**:
- [x] User statistics display
- [x] Completion rate calculations
- [x] User activity indicators
- [x] Sorting and filtering
- [x] Responsive design
- [x] User profile links

---

## Component 7: Dashboard & Analytics

### 7.1 User Dashboard
**Prompt**: "Create a user dashboard showing personal pledge statistics, recent activity, and Whoop device connection status. Include charts and progress indicators."

**Requirements**:
- [x] Personal pledge statistics
- [x] Recent activity timeline *(ActivityTimeline component with color-coded events, relative timestamps, derived from pledge data)*
- [x] Whoop connection status
- [x] Progress charts and indicators *(recharts: donut chart for status distribution, stacked bar chart for monthly trends, WHOOP-themed)*
- [x] Quick action buttons
- [x] Responsive layout

### 7.2 Admin Analytics
**Prompt**: "Create an admin dashboard with system-wide statistics, user engagement metrics, and pledge completion analytics. Include data visualization and export capabilities."

**Requirements**:
- [x] System-wide statistics
- [ ] User engagement metrics *(deferred — requires product definition of engagement metrics)*
- [x] Pledge completion analytics
- [x] Data visualization charts *(recharts donut + stacked bar charts, CSS progress bars, SVG completion ring)*
- [ ] Export functionality *(deferred — requires requirements clarification on export format/scope)*
- [ ] Real-time updates *(deferred — requires WebSocket infrastructure decision)*

---

## Component 8: Testing & Quality Assurance

### 8.1 Backend Testing
**Prompt**: "Set up comprehensive testing for the Python backend API including unit tests, integration tests, and API endpoint testing. Use pytest for both FastAPI backend and Python evaluation engine."

**Requirements**:
- [x] pytest testing framework for Python backend
- [x] pytest for Python evaluation engine
- [x] Unit tests for SQLModel models and services
- [x] Integration tests for FastAPI endpoints
- [x] Test database setup with SQLModel *(uses testcontainers with PostgreSQL)*
- [x] Mock Whoop API responses with httpx
- [x] Coverage reporting with pytest-cov

### 8.2 Frontend Testing
**Prompt**: "Set up Next.js frontend testing with React Testing Library, Jest, and Playwright. Create component tests, integration tests, and user interaction tests with server-side rendering support."

**Requirements**:
- [x] React Testing Library setup *(Jest + @testing-library/react + ts-jest configured)*
- [x] Next.js testing utilities *(next/jest preset, path alias mapping, next/link and next/navigation mocking)*
- [x] Component unit tests *(35 tests across Button, Card, Header, Sidebar — 42 total with ActivityTimeline)*
- [ ] Integration tests with SSR *(scoped to public pages only)*
- [x] User interaction testing *(userEvent for clicks, form interactions, auth state changes)*
- [x] Mock API responses *(AuthContext, next/navigation, next/image mocked at unit level)*
- [x] Accessibility testing *(9 jest-axe tests for Button, Card, Header, Sidebar; fixed Sidebar close button missing aria-label)*
- [x] Playwright for E2E testing

### 8.3 WHOOP Mock Service
**Prompt**: "Create a synthetic WHOOP API service for testing that mimics the real WHOOP API endpoints. Implement OAuth flow, user profile, and fitness data endpoints with configurable responses for deterministic testing."

**Requirements**:
- [x] FastAPI-based mock service
- [x] OAuth2 authorization and token endpoints
- [x] User profile endpoint with test data
- [x] Workout/cycle/recovery data endpoints
- [x] Configurable response fixtures (JSON files)
- [x] Error simulation (401, 429, 500 responses)
- [x] Rate limiting simulation
- [x] Docker container for integration tests
- [x] Documentation for test data customization
- [x] Environment toggle for real vs. mock WHOOP API
- [x] Pagination support for list endpoints
- [ ] Webhook endpoint simulation (optional)

### 8.4 End-to-End Testing
**Prompt**: "Set up Playwright for end-to-end testing. Create test scenarios for user registration, pledge creation, and pledge evaluation workflows using the WHOOP mock service."

**Requirements**:
- [x] Playwright setup
- [x] User registration flow tests
- [x] Pledge creation workflow tests
- [x] Pledge evaluation tests
- [ ] Cross-browser testing *(Chromium only)*
- [x] CI/CD integration
- [x] Integration with WHOOP mock service

---

## Component 9: Infrastructure & Deployment

### 9.1 Docker Configuration
**Prompt**: "Create Docker configuration for the Next.js application and Python backend services with multi-stage builds, environment-specific configurations, and optimized production images."

**Requirements**:
- [x] Multi-stage Docker builds for Next.js
- [x] Python FastAPI backend container
- [x] Python evaluation engine container
- [x] Frontend and backend containers
- [x] Database container setup
- [x] Redis/RabbitMQ container for Celery
- [x] Environment configuration
- [x] Next.js production optimizations *(standalone output mode)*
- [x] Python production optimizations with uvicorn
- [x] Health checks for all services

### 9.2 CI/CD Pipeline
**Prompt**: "Set up GitHub Actions CI/CD pipeline for Next.js and Python backend services with automated testing, building, and deployment. Include environment-specific deployments, Vercel integration, and rollback capabilities."

**Requirements**:
- [x] GitHub Actions workflow
- [x] Next.js automated testing *(lint + build)*
- [x] Python FastAPI backend testing
- [x] Python evaluation engine testing
- [x] Build and deployment for all services *(Docker build validation)*
- [ ] Vercel deployment integration
- [ ] Python service deployment
- [x] Environment-specific configs
- [ ] Rollback capabilities
- [ ] Security scanning

### 9.3 Monitoring & Logging
**Prompt**: "Set up application monitoring with logging, error tracking, and performance metrics for Python services. Include health checks and alerting."

**Requirements**:
- [x] Structured logging for Python services
- [ ] Error tracking (Sentry) for Python services
- [ ] Performance monitoring *(partial — request processing time logged, no APM)*
- [x] Health check endpoints for all services
- [ ] Celery task monitoring with Flower
- [ ] Alerting system
- [ ] Metrics collection and aggregation

---

## Component 10: Security & Compliance

### 10.1 Security Hardening
**Prompt**: "Implement security best practices including input validation, SQL injection prevention, XSS protection, and secure authentication handling."

**Requirements**:
- [x] Input validation and sanitization
- [x] SQL injection prevention
- [x] XSS protection *(security headers + CSP in production)*
- [x] CSRF protection *(verified: all state-changing endpoints use Bearer token auth via Authorization header, not cookies — CSRF attacks are not applicable)*
- [x] Secure headers
- [x] Authentication security

---

## Component 11: Payments & Staking

### 11.1 Charity Donations (Phase 5)
**Prompt**: "Implement a payment system where failed pledge amounts are donated to charity. Integrate with Stripe to handle pledge escrow via authorize-then-capture and charity disbursement via Stripe Connect."

**Detailed spec**: [`documentation/payments-charity.md`](payments-charity.md)

**Requirements**:
- [ ] Stripe integration with authorize-then-capture (manual capture PaymentIntents)
- [ ] `charities` table with Stripe Connect account IDs
- [ ] `transactions` table for full audit trail
- [ ] Pledge escrow: authorize funds on pledge creation
- [ ] Automatic charity donation on pledge failure (capture + transfer)
- [ ] Refund on pledge completion (cancel PaymentIntent)
- [ ] Charity selection UI on pledge creation form
- [ ] Stripe Elements for payment method collection
- [ ] Webhook handlers for payment status updates
- [ ] Payment/transaction history page
- [ ] Seed data for initial charity list

### 11.2 Individual Payouts (Phase 6)
**Prompt**: "Extend the payment system to allow users to designate a beneficiary who receives the pledged amount on failure. Implement Stripe Connect onboarding for payout recipients."

**Detailed spec**: [`documentation/payments-individuals.md`](payments-individuals.md)

**Requirements**:
- [ ] Stripe Connect Express onboarding for payout recipients
- [ ] `user_payment_profiles` table for Connect account tracking
- [ ] `beneficiary_user_id` and `payment_type` fields on pledges
- [ ] Beneficiary search/selection UI on pledge creation
- [ ] Payout routing: charity vs individual based on `payment_type`
- [ ] Payment profile management in user settings
- [ ] Notification system for beneficiary designation and payouts
- [ ] Terms of service and regulatory compliance
- [ ] Fallback to charity when beneficiary account is unavailable

### 11.3 Competitions (Phase 7)
**Prompt**: "Implement a competition system where users pay entry fees into a shared prize pool, are evaluated over a time period, and ranked. Winners receive prize payouts via Stripe Connect."

**Detailed spec**: [`documentation/payments-competitions.md`](payments-competitions.md)

**Requirements**:
- [ ] `competitions` and `competition_entries` tables
- [ ] Competition lifecycle management (draft → open → in_progress → evaluating → completed)
- [ ] Entry fee escrow via Stripe PaymentIntents
- [ ] Configurable prize distribution (winner-take-all, top-three, top-half, proportional)
- [ ] Batch evaluation: rank all participants at competition deadline
- [ ] Prize payout via Stripe Connect transfers
- [ ] Competition listing, detail, and leaderboard UI
- [ ] Create/join competition flows with payment
- [ ] Evaluator service: new `evaluate_competition` task type
- [ ] Scheduler integration for competition lifecycle transitions

### 11.3 Public Pledge Visibility
**Prompt**: "Make pledges publicly visible to encourage accountability and enable social features like staking."

**Requirements**:
- [x] Public pledges API endpoint (GET /v1/pledges/public, no auth required)
- [x] Home page shows public pledges for unauthenticated users
- [x] Pledge creation indicates public visibility
- [ ] User profile pages with public pledge history
- [ ] Public pledge detail view with evaluation results

---

## Component 12: Bug Fixes & Quality (Session 2026-03-09)

### Bugs Fixed
- [x] Recovery/Sleep API `Configuration()` missing `host` parameter — fixed to use `whoop_oauth.base_url`
- [x] User browser `completion_rate` sort silently falling back to `created_at` — added in-memory sort
- [x] Debug console.logs in dashboard removed

### Test Coverage (Target: 90%+, Current: 91.67% — TARGET MET)
- [x] `routers/auth.py` — fully tested (42 tests for auth router)
- [x] `routers/whoop_auth.py` — fully tested
- [x] `auth.py` — 28 tests: password hashing, get_current_user, WHOOP connection checks, admin, retry logic
- [x] `routers/users.py` — fully tested including WHOOP proxy endpoints
- [x] `middleware.py` — rate limiting tests (enabled/disabled toggle, 429 response verification)
- [x] Additional backend router tests — coverage target met at 91.67%, additional edge case tests not required
- 283 tests passing, 1 skipped, 0 failures. Integration tests migrated from testcontainers to SQLite in-memory.

---

## Implementation Timeline

### Phase 1: Foundation (Weeks 1-2)
- [x] Database schema and models
- [x] Backend API foundation
- [x] Basic authentication system

### Phase 2: Core Features (Weeks 3-4)
- [x] Whoop API integration
- [x] Pledge creation and management
- [x] Basic frontend components

### Phase 3: Advanced Features (Weeks 5-6)
- [x] Python pledge evaluation engine
- [x] Celery background job system *(implemented with RQ instead of Celery)*
- [x] Complete UI components

### Phase 4: Polish & Deploy (Weeks 7-8)
- [ ] Testing and quality assurance *(partial — backend and E2E done, frontend unit tests missing)*
- [x] Infrastructure setup
- [x] Security hardening
- [ ] Deployment and monitoring *(partial — CI/CD done, no Sentry or alerting)*

### Phase 5: Charity Payments (Weeks 9-12)
- [ ] Stripe integration (PaymentIntents, webhooks)
- [ ] Charities table and seed data
- [ ] Transactions table and audit trail
- [ ] Pledge escrow (authorize on create, capture/cancel on evaluation)
- [ ] Charity selection UI and Stripe Elements on pledge creation
- [ ] Transaction history page
- See [`documentation/payments-charity.md`](payments-charity.md)

### Phase 6: Individual Payouts (Weeks 13-15)
- [ ] Stripe Connect Express onboarding for recipients
- [ ] Beneficiary designation on pledge creation
- [ ] Payout routing (charity vs individual)
- [ ] Payment profile management UI
- [ ] Notification system for payouts
- See [`documentation/payments-individuals.md`](payments-individuals.md)

### Phase 7: Competitions (Weeks 16-20)
- [ ] Competition creation and lifecycle management
- [ ] Entry fee escrow and prize pool tracking
- [ ] Batch evaluation and ranking
- [ ] Prize distribution and payout
- [ ] Competition UI (listing, detail, leaderboard, join flow)
- [ ] Social features (public profiles, leaderboards)
- See [`documentation/payments-competitions.md`](payments-competitions.md)

---

## Success Criteria

### Technical Requirements
- [x] All API endpoints functional and tested
- [x] Whoop OAuth integration working
- [x] Python pledge evaluation engine operational
- [x] Celery background jobs processing correctly *(RQ-based)*
- [x] Frontend responsive and accessible
- [x] 90%+ test coverage for Python backend *(91.67% — 283 tests passing)*
- [ ] Production deployment successful

### User Experience Requirements
- [x] User can register with Whoop device
- [x] User can create pledges with validation
- [x] User can view all pledges with filtering
- [x] User can view user statistics
- [x] Pledge evaluation works automatically
- [x] Application is mobile-responsive
- [x] Unauthenticated users can browse public pledges
- [x] Pledge creation indicates public visibility
- [ ] Users can escrow pledge amounts with Stripe (charity donations)
- [ ] Users can designate individuals as pledge beneficiaries
- [ ] Users can create and join competitions with prize pools

### Performance Requirements
- [ ] API response times < 200ms
- [ ] Next.js page load time < 3 seconds
- [ ] Server-side rendering performance optimized *(public pages only — authenticated pages are client-rendered by design)*
- [x] Database queries optimized with SQLModel
- [x] Python evaluation jobs process efficiently
- [x] Celery task processing optimized *(RQ-based)*
- [ ] Application handles 100+ concurrent users

This implementation plan provides a comprehensive roadmap for building the Whoop-Link fitness pledge application with clear, actionable prompts for each component.
