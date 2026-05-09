import { test, expect } from '@playwright/test';
import { MOCK_PLEDGE_DATA, formatDeadlineForForm } from './fixtures/mock-data';

/**
 * E2E Tests for Pledge Creation Workflow
 *
 * Tests the complete pledge creation process including:
 * - Form validation
 * - Pledge submission
 * - Success confirmation
 * - Pledge listing
 */

test.describe('Pledge Creation Workflow', () => {
  // Authenticate before each test
  test.beforeEach(async ({ page }) => {
    // Navigate to home and authenticate
    await page.goto('/');

    const signInButton = page.locator('button[title="Sign in with Whoop"]');
    if (await signInButton.isVisible({ timeout: 3000 })) {
      // Use the popup-based authentication
      const popupPromise = page.waitForEvent('popup');
      await signInButton.click();

      const popup = await popupPromise;
      await popup.waitForLoadState('networkidle');

      // Handle OAuth flow in popup
      try {
        const whoopButton = popup.locator('button:has-text("Sign in with Whoop")');
        if (await whoopButton.isVisible({ timeout: 3000 })) {
          await whoopButton.click();
          await popup.waitForLoadState('networkidle');
        }
      } catch {
        // Already navigated
      }

      // Wait for popup to close
      await popup.waitForEvent('close', { timeout: 15000 });

      // Wait longer for session to be established
      await page.waitForTimeout(3000);

      // Verify authentication succeeded
      await page.waitForSelector('text=/Sign out/i', { timeout: 5000 });
    }
  });

  test('should display pledge creation form with all required fields', async ({ page }) => {
    // Navigate to create pledge page
    await page.goto('/pledges/create');

    // Verify form is displayed
    await expect(page.locator('h1:has-text("Create New Pledge")')).toBeVisible();

    // Verify all form fields are present
    await expect(page.locator('#criterion')).toBeVisible();
    await expect(page.locator('#target')).toBeVisible();
    await expect(page.locator('#amount')).toBeVisible();
    await expect(page.locator('#deadline-date')).toBeVisible();
    await expect(page.locator('#deadline-time')).toBeVisible();

    // Verify submit button
    await expect(page.locator('button[type="submit"]')).toBeVisible();

    // Verify cancel button
    await expect(page.locator('button:has-text("Cancel")')).toBeVisible();
  });

  test('should validate form inputs correctly', async ({ page }) => {
    await page.goto('/pledges/create');

    // Submit button should be disabled initially if no amount entered
    const submitButton = page.locator('button[type="submit"]:has-text("Create Pledge")');

    // Clear amount field and check validation
    await page.locator('#amount').fill('');
    await expect(submitButton).toBeDisabled();

    // Enter invalid amount (too low)
    await page.locator('#amount').fill('0.001');
    // Form should show validation hint
    await expect(page.locator('text=/Please fill in all required fields/i')).toBeVisible();

    // Enter invalid amount (too high)
    await page.locator('#amount').fill('100000');
    await expect(submitButton).toBeDisabled();

    // Enter valid amount
    await page.locator('#amount').fill('25.00');

    // Need to also set deadline to make form valid
    const deadline = formatDeadlineForForm(48);
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    // Submit button should be enabled
    await expect(submitButton).toBeEnabled();
  });

  test('should successfully create a running distance pledge', async ({ page }) => {
    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.running_distance;
    const deadline = formatDeadlineForForm(48);

    // Fill in the form
    await page.locator('#criterion').selectOption('running_distance');
    await page.locator('#target').fill(pledgeData.target_value.toString());
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    // Verify summary is updated
    await expect(page.locator('text=/Run.*km/i').first()).toBeVisible();
    await expect(page.locator(`text=/$${pledgeData.amount}/`).first()).toBeVisible();

    // Submit the form
    await page.locator('button[type="submit"]:has-text("Create Pledge")').click();

    // Wait for success message
    await expect(page.locator('text=/Pledge Created/i').first()).toBeVisible({ timeout: 10000 });

    // Should redirect to pledges page
    await page.waitForURL(/\/pledges(?!\/create)/, { timeout: 5000 });

    // Verify pledge appears in the list
    await expect(page.locator('text=/Run.*km/i').first()).toBeVisible();
  });

  test('should successfully create a cycling time pledge', async ({ page }) => {
    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.cycling_distance;
    const deadline = formatDeadlineForForm(72);

    // Fill in the form
    await page.locator('#criterion').selectOption('cycling_distance');
    await page.locator('#target').fill(pledgeData.target_value.toString());
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    // Verify summary shows correct task
    await expect(page.locator('text=/Cycle.*km/i').first()).toBeVisible();

    // Submit the form
    await page.locator('button[type="submit"]:has-text("Create Pledge")').click();

    // Wait for success and redirect
    await expect(page.locator('text=/Pledge Created/i').first()).toBeVisible({ timeout: 10000 });
    await page.waitForURL(/\/pledges(?!\/create)/, { timeout: 5000 });

    // Verify pledge appears in the list
    await expect(page.locator('text=/Cycle.*km/i').first()).toBeVisible();
  });

  test('should successfully create a strength training pledge', async ({ page }) => {
    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.strength_sessions;
    const deadline = formatDeadlineForForm(96);

    // Fill in the form
    await page.locator('#criterion').selectOption('strength_sessions');
    await page.locator('#target').fill(pledgeData.target_value.toString());
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    // Verify summary shows sessions
    await expect(page.locator('text=/Lift.*sessions/i').first()).toBeVisible();

    // Submit the form
    await page.locator('button[type="submit"]:has-text("Create Pledge")').click();

    // Wait for success
    await expect(page.locator('text=/Pledge Created/i').first()).toBeVisible({ timeout: 10000 });
    await page.waitForURL(/\/pledges(?!\/create)/, { timeout: 5000 });
  });

  test('should successfully create a recovery score pledge', async ({ page }) => {
    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.recovery_score;
    const deadline = formatDeadlineForForm(48);

    // Fill in the form
    await page.locator('#criterion').selectOption('recovery_score');
    await page.locator('#target').fill(pledgeData.target_value.toString());
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    // Verify summary
    await expect(page.locator('text=/Recover.*%/i').first()).toBeVisible();

    // Submit
    await page.locator('button[type="submit"]:has-text("Create Pledge")').click();

    await expect(page.locator('text=/Pledge Created/i').first()).toBeVisible({ timeout: 10000 });
    await page.waitForURL(/\/pledges(?!\/create)/, { timeout: 5000 });
  });

  test('should successfully create a sleep hours pledge', async ({ page }) => {
    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.sleep_hours;
    const deadline = formatDeadlineForForm(48);

    // Fill in the form
    await page.locator('#criterion').selectOption('sleep_hours');
    await page.locator('#target').fill(pledgeData.target_value.toString());
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    // Verify summary
    await expect(page.locator('text=/Sleep.*hours/i').first()).toBeVisible();

    // Submit
    await page.locator('button[type="submit"]:has-text("Create Pledge")').click();

    await expect(page.locator('text=/Pledge Created/i').first()).toBeVisible({ timeout: 10000 });
    await page.waitForURL(/\/pledges(?!\/create)/, { timeout: 5000 });
  });

  test('should allow canceling pledge creation', async ({ page }) => {
    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.running_distance;
    const deadline = formatDeadlineForForm(48);

    // Fill in the form partially
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);

    // Click cancel button
    await page.locator('button:has-text("Cancel")').click();

    // Should navigate back to pledges list
    await page.waitForURL(/\/pledges(?!\/create)/);
  });

  test('should update summary when form values change', async ({ page }) => {
    await page.goto('/pledges/create');

    // Start with running distance
    await page.locator('#criterion').selectOption('running_distance');
    await page.locator('#target').fill('5');
    await expect(page.locator('text=/Run 5 km/i').first()).toBeVisible();

    // Change to cycling
    await page.locator('#criterion').selectOption('cycling_distance');
    await page.locator('#target').fill('10');
    await expect(page.locator('text=/Cycle 10 km/i').first()).toBeVisible();

    // Change amount
    await page.locator('#amount').fill('50.00');
    await expect(page.locator('text=/$50/i').first()).toBeVisible();

    // Change target value
    await page.locator('#target').fill('20');
    await expect(page.locator('text=/Cycle 20 km/i').first()).toBeVisible();
  });

  test('should handle API errors gracefully', async ({ page }) => {
    // Mock an API error by using an invalid session or route
    // This test assumes the API might fail under certain conditions

    await page.goto('/pledges/create');

    const pledgeData = MOCK_PLEDGE_DATA.running_distance;
    const deadline = formatDeadlineForForm(48);

    // Intercept the API call and force an error
    await page.route('**/api/pledges', (route) => {
      route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ error: 'Internal server error' }),
      });
    });

    // Fill and submit the form
    await page.locator('#criterion').selectOption('running_distance');
    await page.locator('#target').fill(pledgeData.target_value.toString());
    await page.locator('#amount').fill(pledgeData.amount.toString());
    await page.locator('#deadline-date').fill(deadline.date);
    await page.locator('#deadline-time').fill(deadline.time);

    await page.locator('button[type="submit"]:has-text("Create Pledge")').click();

    // Should display error message
    await expect(page.locator('text=/Error/i')).toBeVisible({ timeout: 5000 });
  });
});
