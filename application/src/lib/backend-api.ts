/**
 * Server-side API utilities for calling the backend API.
 * These functions should only be used in Server Components, Server Actions, or Route Handlers.
 */

import { getServerSession } from 'next-auth';
import { authOptions } from '@/auth';

const API_BASE_URL = process.env.API_INTERNAL_URL || process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/v1';

/**
 * Get the authentication token from the current session.
 * @returns The access token or null if not authenticated
 */
async function getAuthToken(): Promise<string | null> {
  const session = await getServerSession(authOptions);
  return session?.accessToken || null;
}

/**
 * Make an authenticated request to the backend API.
 */
async function backendFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = await getAuthToken();

  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `API request failed: ${response.status}`);
  }

  return response.json();
}

// Pledge API functions
export async function getPledges() {
  return backendFetch<any[]>('/pledges');
}

export async function getPledge(id: number) {
  return backendFetch<any>(`/pledges/${id}`);
}

export async function createPledge(data: any) {
  return backendFetch<any>('/pledges', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updatePledge(id: number, data: any) {
  return backendFetch<any>(`/pledges/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deletePledge(id: number) {
  return backendFetch<void>(`/pledges/${id}`, {
    method: 'DELETE',
  });
}

// User API functions
export async function getUsers() {
  return backendFetch<any[]>('/users');
}

export async function getUser(id: number) {
  return backendFetch<any>(`/users/${id}`);
}

export async function getCurrentUser() {
  return backendFetch<any>('/users/me');
}

export async function updateUser(id: number, data: any) {
  return backendFetch<any>(`/users/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

// System API functions
export async function getHealth() {
  return backendFetch<any>('/health');
}
