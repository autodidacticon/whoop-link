# Payment Implementation: Individual Payouts

## Overview

Users can designate another user as the beneficiary of a failed pledge. If the pledge creator fails, the escrowed amount is paid out to the beneficiary. This builds on the charity payment infrastructure (Stripe integration, escrow, transactions table) and adds Stripe Connect for user payouts.

## Prerequisites

- Charity payment flow fully implemented (Stripe integration, escrow, transactions table)
- Stripe Connect configured for the platform

## Architecture

```
User A creates pledge → designates User B as beneficiary
                       → Stripe PaymentIntent (authorize only)
                                    ↓
                         Evaluator determines outcome
                                    ↓
                    ┌───────────────┴───────────────┐
                    ↓                               ↓
              Pledge completed                Pledge failed
              → Cancel PaymentIntent          → Capture PaymentIntent
              → Refund User A                 → Transfer to User B (Stripe Connect)
              → Record transaction            → Record transaction + notify both
```

## Database Schema

### New Tables

```sql
-- User payment profiles for receiving payouts
CREATE TABLE user_payment_profiles (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  stripe_connect_account_id TEXT NOT NULL,
  onboarding_complete BOOLEAN NOT NULL DEFAULT FALSE,
  payouts_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_user_payment_profiles_user ON user_payment_profiles (user_id);
CREATE UNIQUE INDEX uq_user_payment_profiles_stripe ON user_payment_profiles (stripe_connect_account_id);
```

### Pledges Table Changes

```sql
ALTER TABLE pledges
  ADD COLUMN beneficiary_user_id BIGINT REFERENCES users (id),
  ADD COLUMN payment_type TEXT NOT NULL DEFAULT 'charity'
    CHECK (payment_type IN ('charity', 'individual'));
```

### Transactions Table Changes

```sql
-- Add to existing transactions table
ALTER TABLE transactions
  ADD COLUMN to_user_id BIGINT REFERENCES users (id);

-- Update type check constraint
ALTER TABLE transactions
  DROP CONSTRAINT transactions_type_check,
  ADD CONSTRAINT transactions_type_check
    CHECK (type IN ('escrow', 'capture', 'refund', 'donation', 'payout'));
```

## API Endpoints

### Payment Profile (Stripe Connect Onboarding)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/v1/users/me/payment-profile` | Yes | Start Stripe Connect onboarding |
| GET | `/v1/users/me/payment-profile` | Yes | Get onboarding status |
| GET | `/v1/users/me/payment-profile/onboarding-link` | Yes | Get/refresh onboarding link |

### Pledge Creation (Updated)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/v1/pledges` | Yes | Now accepts `payment_type` and `beneficiary_user_id` |

### User Search (for beneficiary selection)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/v1/users/search?q=` | Yes | Search users by username for beneficiary selection |

## Implementation Steps

### Backend

- [ ] Add `user_payment_profiles` table to migration
- [ ] Create SQLModel model for UserPaymentProfile
- [ ] Add `beneficiary_user_id` and `payment_type` to Pledge model
- [ ] Create Stripe Connect onboarding flow:
  - Create Express account for user
  - Generate onboarding link
  - Handle `account.updated` webhook for onboarding completion
- [ ] Update `PledgeCreate` schema to accept `payment_type` and `beneficiary_user_id`
- [ ] Validate beneficiary:
  - User exists
  - User has completed Stripe Connect onboarding
  - User is not the pledge creator
- [ ] Update payment service:
  - `capture_and_payout(pledge)` → Capture + Transfer to beneficiary's Connect account
  - Reuse `cancel_escrow()` for completions
- [ ] Update evaluator integration:
  - On failure: route to `capture_and_donate()` or `capture_and_payout()` based on `payment_type`
- [ ] Add user search endpoint for beneficiary selection
- [ ] Notification service: notify beneficiary when designated and when payout occurs

### Frontend

- [ ] Payment type selector on pledge creation (Charity vs Individual)
- [ ] Beneficiary user search/select component
- [ ] Stripe Connect onboarding flow in user settings
- [ ] Payout status indicator on payment profile page
- [ ] Beneficiary notification UI
- [ ] Display beneficiary info on pledge cards

### Stripe Configuration

- [ ] Enable Stripe Connect Express accounts
- [ ] Configure Connect onboarding redirect URLs
- [ ] Add webhook events:
  - `account.updated` (onboarding status)
  - `transfer.created`, `transfer.failed`
  - `payout.created`, `payout.failed`
- [ ] Set platform fee percentage (if applicable)

## Verifiability

All verifiability from the charity flow applies, plus:

1. **Stripe Connect transfers**: Each payout has a Transfer ID linking platform capture to beneficiary payout
2. **Beneficiary confirmation**: Beneficiary can see incoming transfers in their Stripe Connect dashboard
3. **Both parties notified**: Creator and beneficiary receive transaction confirmations
4. **Immutable designation**: `beneficiary_user_id` cannot be changed after pledge creation (prevents manipulation)

## Regulatory Considerations

- **Money transmission**: Stripe Connect handles regulatory compliance for payouts in supported countries
- **KYC**: Stripe Connect Express requires identity verification for recipients
- **Tax reporting**: Stripe issues 1099s for US recipients exceeding thresholds
- **Terms of service**: Users must accept terms covering:
  - Pledge is a binding commitment
  - Beneficiary designation is irrevocable
  - Platform is not liable for disputes between users
- **Geographic restrictions**: Limited to countries where Stripe Connect Express is available

## Edge Cases

- **Beneficiary deletes account**: Pledge fails → funds go to platform-selected charity fallback
- **Beneficiary's Connect account deactivated**: Same fallback as above
- **Creator and beneficiary are the same**: Rejected at validation
- **Beneficiary hasn't completed onboarding**: Pledge creation blocked until onboarding complete
- **Payout fails**: Retry with exponential backoff; after 3 failures, fall back to charity donation and notify both parties
