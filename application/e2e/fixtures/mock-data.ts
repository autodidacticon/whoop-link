/**
 * Mock Data Configuration for E2E Tests
 *
 * This file contains test data configurations for the WHOOP mock service.
 * The mock service uses these patterns to generate deterministic responses.
 */

export const MOCK_USER = {
  user_id: 123456,
  email: 'test.user@whoop.com',
  first_name: 'Test',
  last_name: 'User',
};

export const MOCK_OAUTH_CREDENTIALS = {
  client_id: 'mock_client_id',
  client_secret: 'mock_client_secret',
};

export const MOCK_PLEDGE_DATA = {
  running_distance: {
    evaluation_criterion: 'running_distance',
    target_value: 5,
    target_unit: 'km',
    amount: 25.00,
  },
  running_time: {
    evaluation_criterion: 'running_time',
    target_value: 30,
    target_unit: 'minutes',
    amount: 25.00,
  },
  cycling_distance: {
    evaluation_criterion: 'cycling_distance',
    target_value: 10,
    target_unit: 'km',
    amount: 30.00,
  },
  strength_sessions: {
    evaluation_criterion: 'strength_sessions',
    target_value: 3,
    target_unit: 'sessions',
    amount: 20.00,
  },
  recovery_score: {
    evaluation_criterion: 'recovery_score',
    target_value: 70,
    target_unit: '%',
    amount: 15.00,
  },
  sleep_hours: {
    evaluation_criterion: 'sleep_hours',
    target_value: 8,
    target_unit: 'hours',
    amount: 20.00,
  },
};

/**
 * Generate a deadline that's valid (between 24 hours and 7 days from now)
 */
export function generateValidDeadline(hoursFromNow: number = 48): string {
  const deadline = new Date();
  deadline.setHours(deadline.getHours() + hoursFromNow);
  return deadline.toISOString();
}

/**
 * Format deadline for form input (date and time separate)
 */
export function formatDeadlineForForm(hoursFromNow: number = 48): { date: string; time: string } {
  const deadline = new Date();
  deadline.setHours(deadline.getHours() + hoursFromNow);

  // Format as YYYY-MM-DD
  const date = deadline.toISOString().split('T')[0];

  // Format as HH:MM
  const time = deadline.toTimeString().slice(0, 5);

  return { date, time };
}
