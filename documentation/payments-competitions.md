# Payment Implementation: Competitions

## Overview

Users create or join competitions where participants pay an entry fee into a shared prize pool. At the competition deadline, all participants are evaluated and ranked. Prize distribution follows configurable rules (winner-take-all, top-N split, proportional). Competitions can be short sprints or long-running challenges.

## Prerequisites

- Charity payment flow fully implemented (Stripe, escrow, transactions)
- Individual payout flow fully implemented (Stripe Connect for user payouts)

## Architecture

```
Organizer creates competition → sets rules, entry fee, duration
                                              ↓
Users join → Stripe PaymentIntent per entry → funds held in escrow
                                              ↓
                              Competition deadline reached
                                              ↓
                         Evaluator batch-evaluates all entries
                              → ranks participants by metric
                                              ↓
                    ┌──────────────┬───────────┴──────────────┐
                    ↓              ↓                          ↓
              Winners          Non-winners              Organizer
              → Prize payout   → Entry fee captured      → Optional cut
              via Connect      → Donated or retained      (configurable)
```

## Database Schema

### New Tables

```sql
CREATE TYPE competition_status AS ENUM (
  'draft',        -- Organizer setting up, not yet open
  'open',         -- Accepting entries
  'in_progress',  -- Started, no new entries
  'evaluating',   -- Deadline passed, evaluation in progress
  'completed',    -- Results finalized, payouts done
  'cancelled'     -- Cancelled before completion
);

CREATE TYPE prize_distribution AS ENUM (
  'winner_take_all',   -- 1st place gets entire pool
  'top_three',         -- 50/30/20 split
  'top_half',          -- Even split among top 50%
  'proportional'       -- Proportional to performance
);

CREATE TABLE competitions (
  id BIGSERIAL PRIMARY KEY,
  organizer_user_id BIGINT NOT NULL REFERENCES users (id),
  name TEXT NOT NULL,
  description TEXT,
  evaluation_criterion evaluation_criterion NOT NULL,
  target_unit TEXT NOT NULL,
  entry_fee NUMERIC(10,2) NOT NULL CHECK (entry_fee > 0),
  min_participants INT NOT NULL DEFAULT 2,
  max_participants INT,
  prize_distribution prize_distribution NOT NULL DEFAULT 'winner_take_all',
  platform_fee_percent NUMERIC(5,2) NOT NULL DEFAULT 0,
  charity_id BIGINT REFERENCES charities (id),  -- For unclaimed/forfeited funds
  starts_at TIMESTAMPTZ NOT NULL,
  ends_at TIMESTAMPTZ NOT NULL,
  status competition_status NOT NULL DEFAULT 'draft',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CHECK (ends_at > starts_at),
  CHECK (platform_fee_percent >= 0 AND platform_fee_percent <= 20)
);

CREATE INDEX idx_competitions_status ON competitions (status);
CREATE INDEX idx_competitions_ends_at ON competitions (ends_at);
CREATE INDEX idx_competitions_organizer ON competitions (organizer_user_id);

CREATE TABLE competition_entries (
  id BIGSERIAL PRIMARY KEY,
  competition_id BIGINT NOT NULL REFERENCES competitions (id) ON DELETE CASCADE,
  user_id BIGINT NOT NULL REFERENCES users (id),
  pledge_id BIGINT REFERENCES pledges (id),  -- Optional linked pledge
  stripe_payment_intent_id TEXT,
  actual_value DOUBLE PRECISION,  -- Filled during evaluation
  placement INT,                   -- Rank after evaluation
  prize_amount NUMERIC(10,2),     -- Prize won (if any)
  status TEXT NOT NULL DEFAULT 'entered'
    CHECK (status IN ('entered', 'active', 'evaluated', 'paid_out', 'forfeited', 'refunded')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (competition_id, user_id)  -- One entry per user per competition
);

CREATE INDEX idx_comp_entries_competition ON competition_entries (competition_id);
CREATE INDEX idx_comp_entries_user ON competition_entries (user_id);
CREATE INDEX idx_comp_entries_status ON competition_entries (status);
```

### Transactions Table Changes

```sql
-- Add competition support to existing transactions table
ALTER TABLE transactions
  ADD COLUMN competition_id BIGINT REFERENCES competitions (id),
  ADD COLUMN competition_entry_id BIGINT REFERENCES competition_entries (id);

-- Update type check constraint
ALTER TABLE transactions
  DROP CONSTRAINT transactions_type_check,
  ADD CONSTRAINT transactions_type_check
    CHECK (type IN (
      'escrow', 'capture', 'refund', 'donation', 'payout',
      'entry_fee', 'prize', 'platform_fee'
    ));
```

## API Endpoints

### Competition Management

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/v1/competitions` | Yes | Create a competition |
| GET | `/v1/competitions` | No | List competitions (filterable by status) |
| GET | `/v1/competitions/{id}` | No | Competition details + leaderboard |
| PUT | `/v1/competitions/{id}` | Yes | Update competition (organizer only, draft status only) |
| POST | `/v1/competitions/{id}/publish` | Yes | Open competition for entries |
| POST | `/v1/competitions/{id}/cancel` | Yes | Cancel competition, refund all entries |

### Competition Entries

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/v1/competitions/{id}/entries` | Yes | Join competition (triggers Stripe escrow) |
| GET | `/v1/competitions/{id}/entries` | No | List entries / leaderboard |
| DELETE | `/v1/competitions/{id}/entries/me` | Yes | Withdraw (before start only, triggers refund) |

### Results

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/v1/competitions/{id}/results` | No | Final rankings and prize distribution |

## Implementation Steps

### Backend

- [ ] Add competition tables to migration
- [ ] Create SQLModel models: Competition, CompetitionEntry
- [ ] Create competition router with CRUD endpoints
- [ ] Competition lifecycle management:
  - Draft → Open (publish): validate min settings, open for entries
  - Open → In Progress: automatic when `starts_at` reached (scheduled job)
  - In Progress → Evaluating: automatic when `ends_at` reached
  - Evaluating → Completed: after all entries evaluated and prizes distributed
- [ ] Entry flow:
  - Validate user has WHOOP connected
  - Validate competition is open and not full
  - Create Stripe PaymentIntent for entry fee
  - Create CompetitionEntry record
- [ ] Batch evaluation service:
  - New evaluator task: `evaluate_competition(competition_id)`
  - Fetch all entries for competition
  - For each entry: fetch WHOOP data for the competition period
  - Rank entries by actual_value (descending)
  - Assign placements
  - Calculate prize distribution
- [ ] Prize distribution service:
  - Calculate prize amounts based on `prize_distribution` type
  - Deduct platform fee if configured
  - Create Stripe Transfers to winners' Connect accounts
  - Capture non-winner entry fees
  - Record all transactions
- [ ] Scheduler integration:
  - Job to transition open → in_progress at `starts_at`
  - Job to trigger evaluation at `ends_at`
- [ ] Cancellation flow:
  - Cancel all PaymentIntents
  - Refund any captured fees
  - Mark all entries as refunded

### Frontend

- [ ] Competition listing page with filters (open, in progress, completed)
- [ ] Competition detail page:
  - Rules and prize structure
  - Participant count and entry status
  - Live leaderboard (during in_progress)
  - Final results (after completed)
- [ ] Create competition form (organizer):
  - Name, description, criterion
  - Entry fee, participant limits
  - Prize distribution type
  - Start/end dates
- [ ] Join competition flow:
  - Stripe payment for entry fee
  - Confirmation with rules acknowledgement
- [ ] Competition dashboard widget on user's main dashboard
- [ ] Competition history in user profile

### Evaluator Service

- [ ] New task type: `evaluate_competition`
  - Fetch competition details from API
  - Fetch all entries
  - For each participant: query WHOOP data for competition date range
  - Calculate actual_value per participant
  - Submit rankings to API
- [ ] Scheduler: register competition evaluation jobs based on `ends_at`
- [ ] Handle partial evaluation failures (some WHOOP data unavailable):
  - Retry individual participant evaluation
  - After max retries: use available data or mark as incomplete

## Prize Distribution Models

### Winner Take All
- 1st place receives 100% of prize pool (minus platform fee)

### Top Three (50/30/20)
- 1st: 50%, 2nd: 30%, 3rd: 20%
- If fewer than 3 participants, redistribute proportionally

### Top Half
- Top 50% of participants split evenly
- Ties: tied participants share the combined prize for their positions

### Proportional
- Prize distributed proportional to each participant's `actual_value`
- Example: If total actual_value across winners is 100km and pool is $500, a participant who ran 20km gets $100
- Floor of $0.50 minimum payout; remainder goes to charity

## Verifiability

All verifiability from charity and individual flows applies, plus:

1. **Public leaderboard**: All participants can see rankings and the data behind them
2. **Data snapshots**: Each entry's `actual_value` is recorded with the evaluation, backed by WHOOP data snapshots stored in `PledgeEvaluation.data_snapshot`
3. **Transparent prize math**: Prize distribution formula is deterministic from the `prize_distribution` type and entry count — anyone can verify
4. **Stripe transfer trail**: Each prize payout has a Transfer ID
5. **Platform fee transparency**: Fee percentage is set at competition creation and immutable after publish

## Edge Cases

- **Min participants not met by start date**: Auto-cancel, refund all entries
- **Single participant**: Allowed only if `min_participants = 1`; they compete against the target value, not other users
- **All participants tie**: Split prize evenly among tied participants
- **WHOOP data unavailable for a participant**: Entry marked `forfeited`; their entry fee goes to prize pool
- **Organizer is also a participant**: Allowed but disclosed — organizer cannot modify competition after publish
- **Competition spans token expiry**: Token refresh service handles this; if refresh fails, participant notified to re-authenticate before deadline
- **Stripe payout fails for a winner**: Retry 3 times, then hold funds for 30 days; if unclaimed, donate to charity
