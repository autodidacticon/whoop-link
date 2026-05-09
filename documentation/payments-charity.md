# Payment Implementation: Charity Donations

## Overview

When a user fails a pledge, the escrowed amount is donated to a charity of their choice. When they succeed, the funds are returned. This is the foundational payment flow that establishes Stripe integration, escrow, and transaction tracking for all subsequent payment models.

## Architecture

```
User creates pledge → Stripe PaymentIntent (authorize only) → Funds held
                                    ↓
                         Evaluator determines outcome
                                    ↓
                    ┌───────────────┴───────────────┐
                    ↓                               ↓
              Pledge completed                Pledge failed
              → Cancel PaymentIntent          → Capture PaymentIntent
              → Refund user                   → Transfer to charity (Stripe Connect)
              → Record transaction            → Record transaction + receipt
```

## Database Schema

### New Tables

```sql
-- Curated list of supported charities
CREATE TABLE charities (
  id BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  description TEXT,
  website_url TEXT,
  logo_url TEXT,
  stripe_account_id TEXT NOT NULL,  -- Stripe Connect account
  ein TEXT,                          -- Tax ID for US charities
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_charities_stripe_account ON charities (stripe_account_id);

-- All financial transactions
CREATE TABLE transactions (
  id BIGSERIAL PRIMARY KEY,
  pledge_id BIGINT REFERENCES pledges (id),
  user_id BIGINT NOT NULL REFERENCES users (id),
  charity_id BIGINT REFERENCES charities (id),
  type TEXT NOT NULL CHECK (type IN ('escrow', 'capture', 'refund', 'donation')),
  amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
  currency TEXT NOT NULL DEFAULT 'usd',
  stripe_payment_intent_id TEXT,
  stripe_transfer_id TEXT,
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending', 'completed', 'failed', 'cancelled')),
  failure_reason TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_transactions_pledge_id ON transactions (pledge_id);
CREATE INDEX idx_transactions_user_id ON transactions (user_id);
CREATE INDEX idx_transactions_status ON transactions (status);
```

### Pledges Table Changes

```sql
ALTER TABLE pledges
  ADD COLUMN charity_id BIGINT REFERENCES charities (id),
  ADD COLUMN stripe_payment_intent_id TEXT;
```

## API Endpoints

### Charities

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/v1/charities` | No | List active charities |
| GET | `/v1/charities/{id}` | No | Get charity details |

### Payment Flow

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/v1/pledges` | Yes | Create pledge + Stripe PaymentIntent (updated) |
| POST | `/v1/webhooks/stripe` | No (Stripe signature) | Handle payment events |

### Transaction History

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/v1/transactions` | Yes | User's transaction history |
| GET | `/v1/transactions/{id}` | Yes | Transaction details |

## Implementation Steps

### Backend

- [ ] Add `charities` and `transactions` tables to migration
- [ ] Create SQLModel models for Charity and Transaction
- [ ] Add `charity_id` and `stripe_payment_intent_id` to Pledge model
- [ ] Install `stripe` Python package
- [ ] Create `payments.py` service module:
  - `create_escrow(pledge, user)` → Stripe PaymentIntent with `capture_method=manual`
  - `capture_and_donate(pledge)` → Capture + Transfer to charity's Connect account
  - `cancel_escrow(pledge)` → Cancel the PaymentIntent
- [ ] Create `/v1/charities` router with list/detail endpoints
- [ ] Create `/v1/webhooks/stripe` endpoint for payment event handling
- [ ] Create `/v1/transactions` router for transaction history
- [ ] Update pledge creation flow:
  - Accept `charity_id` in PledgeCreate schema
  - Create Stripe PaymentIntent on pledge creation
  - Store `stripe_payment_intent_id` on pledge
  - Require valid payment method before pledge is active
- [ ] Update evaluator integration:
  - On pledge failure → call `capture_and_donate()`
  - On pledge completion → call `cancel_escrow()`
  - Record transaction in both cases
- [ ] Seed initial charity data (5-10 fitness/health charities)

### Frontend

- [ ] Add Stripe Elements for payment method collection on pledge creation
- [ ] Charity selection dropdown/cards on pledge creation form
- [ ] Transaction history page under user settings
- [ ] Payment method management (add/remove cards)
- [ ] Display charity info on pledge detail view
- [ ] Receipt/confirmation UI after pledge resolution

### Stripe Configuration

- [ ] Create Stripe account and obtain API keys
- [ ] Set up webhook endpoint and configure events:
  - `payment_intent.succeeded`
  - `payment_intent.canceled`
  - `payment_intent.payment_failed`
  - `transfer.created`
  - `transfer.failed`
- [ ] Onboard charities as Stripe Connect Express accounts
- [ ] Configure Stripe for manual capture (authorize-then-capture flow)

## Verifiability

Payment verifiability is handled at multiple levels:

1. **Stripe as source of truth**: Every financial action has a Stripe PaymentIntent ID or Transfer ID stored in the `transactions` table
2. **Idempotency**: Stripe PaymentIntents are idempotent — retries don't double-charge
3. **Webhook reconciliation**: Stripe webhooks confirm payment outcomes independently of application logic
4. **Audit trail**: The `transactions` table records every state change with timestamps
5. **User-facing**: Users can view their transaction history and link to Stripe receipts
6. **Charity receipts**: Transfer IDs prove donation to the charity's Stripe Connect account

## Edge Cases

- **Pledge cancelled before deadline**: Cancel the PaymentIntent, no charge
- **Payment method expires during pledge**: Webhook notifies, user prompted to update
- **Stripe outage during evaluation**: Evaluator retries with exponential backoff; pledge status updated but payment deferred
- **Dispute/chargeback**: Handled by Stripe's dispute flow; transaction marked as disputed
- **Partial capture**: Not supported — full amount or nothing

## Environment Variables

```
STRIPE_SECRET_KEY=sk_...
STRIPE_PUBLISHABLE_KEY=pk_...
STRIPE_WEBHOOK_SECRET=whsec_...
```
