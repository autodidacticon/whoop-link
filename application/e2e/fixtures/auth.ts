import { Page } from '@playwright/test';

/**
 * Authentication Helper for E2E Tests
 *
 * Provides utilities for handling authentication flows with the WHOOP mock service.
 */

export interface AuthenticatedUser {
  userId: string;
  email: string;
  accessToken: string;
}

/**
 * Authenticate a user through the WHOOP OAuth flow using the mock service.
 * This function simulates the complete OAuth flow including popup handling.
 */
export async function authenticateUser(page: Page): Promise<void> {
  // Navigate to home page
  await page.goto('/');

  // Wait for the page to load
  await page.waitForLoadState('networkidle');

  // Click the login button in the header (icon button with title)
  const loginButton = page.locator('button[title="Sign in with Whoop"]');
  await loginButton.click();

  // Wait for popup to open and handle OAuth flow in popup
  const popupPromise = page.waitForEvent('popup');
  const popup = await popupPromise;

  // Wait for popup to load
  await popup.waitForLoadState('networkidle');

  // Handle the OAuth flow in the popup
  // The popup should navigate through: signin -> WHOOP auth -> callback
  try {
    // Wait for the WHOOP sign-in button in popup (might already be past this)
    const whoopButton = popup.locator('button:has-text("Sign in with Whoop"), button:has-text("Whoop")');
    if (await whoopButton.isVisible({ timeout: 2000 })) {
      await whoopButton.click();
      await popup.waitForLoadState('networkidle');
    }
  } catch {
    // Already past this step
  }

  // Wait for redirect to WHOOP mock authorization page or auto-approval
  try {
    await popup.waitForURL(/localhost:8001\/oauth/, { timeout: 5000 });

    // On the WHOOP mock authorization page, approve the authorization
    const authorizeButton = popup.locator('button:has-text("Authorize"), button[type="submit"]');
    if (await authorizeButton.isVisible({ timeout: 2000 })) {
      await authorizeButton.click();
    }
  } catch {
    // Mock service might auto-approve
  }

  // Wait for popup to close (happens after successful auth)
  await popup.waitForEvent('close', { timeout: 15000 });

  // Wait for main page to update with authenticated state
  await page.waitForTimeout(3000);

  // Verify we're logged in by checking for sign out button
  await page.waitForSelector('text=/Sign out/i', { timeout: 10000 });
}

/**
 * Check if user is currently authenticated
 */
export async function isAuthenticated(page: Page): Promise<boolean> {
  try {
    // Check for session by looking for authenticated user indicators
    const signOutButton = await page.locator('text=/Sign out|Logout/i').count();
    return signOutButton > 0;
  } catch {
    return false;
  }
}

/**
 * Sign out the current user
 */
export async function signOut(page: Page): Promise<void> {
  // Find the user avatar button (has initials as text)
  const userButton = page.locator('button').filter({ hasText: /^[A-Z]$/ }).first();
  await userButton.hover();

  // Wait for dropdown to become visible
  await page.waitForTimeout(500);

  // Click the sign out button - use force option to bypass visibility checks
  const signOutButton = page.locator('button:has-text("Sign out")');
  await signOutButton.click({ force: true });

  // Wait for navigation to complete
  await page.waitForLoadState('networkidle');
}

/**
 * Get session token from the page (useful for API testing)
 */
export async function getSessionToken(page: Page): Promise<string | null> {
  // Execute JavaScript in the browser context to get the session
  const token = await page.evaluate(async () => {
    // Try to get the session from next-auth
    const response = await fetch('/api/auth/session');
    const session = await response.json();
    return session?.accessToken || null;
  });

  return token;
}
