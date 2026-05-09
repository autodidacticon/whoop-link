import { test, expect } from '@playwright/test';
import { authenticateUser, isAuthenticated, signOut } from './fixtures/auth';

/**
 * E2E Tests for User Authentication Flow
 *
 * Tests the complete OAuth flow with WHOOP mock service including:
 * - Initial sign-in
 * - Session persistence
 * - Sign-out
 */

test.describe('User Authentication Flow', () => {
  test('should successfully authenticate with WHOOP OAuth', async ({ page }) => {
    // Navigate to home page
    await page.goto('/');

    // Verify we're not authenticated initially
    const authenticated = await isAuthenticated(page);
    expect(authenticated).toBe(false);

    // Look for sign-in button (icon button with title)
    const signInButton = page.locator('button[title="Sign in with Whoop"]');
    await expect(signInButton).toBeVisible();

    // Start listening for popup before clicking
    const popupPromise = page.waitForEvent('popup');
    await signInButton.click();

    // Wait for popup to open
    const popup = await popupPromise;
    await popup.waitForLoadState('networkidle');

    // Handle OAuth flow in popup
    try {
      const whoopButton = popup.locator('button:has-text("Sign in with Whoop")');
      if (await whoopButton.isVisible({ timeout: 2000 })) {
        await whoopButton.click();
        await popup.waitForLoadState('networkidle');
      }
    } catch {
      // Already navigated
    }

    // Wait for popup to close after auth
    await popup.waitForEvent('close', { timeout: 10000 });

    // Wait for authentication state to update in main window
    await page.waitForTimeout(2000);

    // Verify we're now authenticated
    const authenticatedAfter = await isAuthenticated(page);
    expect(authenticatedAfter).toBe(true);

    // Verify user-specific UI is visible (sign out button in dropdown)
    await expect(page.locator('text=/Sign out/i')).toBeVisible();
  });

  test('should maintain session across page navigation', async ({ page }) => {
    // Authenticate using helper function
    await authenticateUser(page);

    // Verify authentication
    expect(await isAuthenticated(page)).toBe(true);

    // Navigate to different pages
    await page.goto('/pledges');
    await page.waitForLoadState('networkidle');
    expect(await isAuthenticated(page)).toBe(true);

    await page.goto('/users');
    await page.waitForLoadState('networkidle');
    expect(await isAuthenticated(page)).toBe(true);

    // Session should persist across navigation
    await page.goto('/');
    await page.waitForLoadState('networkidle');
    expect(await isAuthenticated(page)).toBe(true);
  });

  test('should successfully sign out', async ({ page }) => {
    // Authenticate using helper function
    await authenticateUser(page);

    // Verify we're authenticated
    expect(await isAuthenticated(page)).toBe(true);

    // Sign out
    await signOut(page);

    // Verify we're signed out
    await page.waitForTimeout(1000);
    expect(await isAuthenticated(page)).toBe(false);

    // Sign-in button should be visible again
    await expect(page.locator('button[title="Sign in with Whoop"]')).toBeVisible();
  });

  test('should handle authentication errors gracefully', async ({ page }) => {
    // Navigate to home page
    await page.goto('/');

    // Try to access a protected route without authentication
    await page.goto('/pledges/create');

    // Should allow access but show sign-in button (app doesn't have route protection)
    const url = page.url();
    const hasAuthUI = url.includes('/auth/') || url.includes('/api/auth/');
    const hasSignInButton = await page.locator('button[title="Sign in with Whoop"]').count() > 0;

    // One of these should be true
    expect(hasAuthUI || hasSignInButton).toBe(true);
  });

  test('should retrieve session token for API calls', async ({ page }) => {
    // Authenticate using helper function
    await authenticateUser(page);

    // Get session from next-auth
    const session = await page.evaluate(async () => {
      const response = await fetch('/api/auth/session');
      return await response.json();
    });

    // Verify session has required fields
    expect(session).toBeTruthy();
    expect(session.accessToken).toBeTruthy();
    expect(session.user).toBeTruthy();
    expect(session.user.id).toBeTruthy();
  });
});
