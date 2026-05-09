/**
 * Client-side hooks for fetching data from Next.js API routes.
 * These hooks call Next.js API routes which in turn call the backend.
 */

import { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';

interface UseApiCallResult<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  refetch: () => void;
}

/**
 * Generic hook for making API calls to Next.js API routes
 */
function useApiCall<T>(
  endpoint: string,
  options?: RequestInit
): UseApiCallResult<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const fetchData = async () => {
    // Don't fetch if auth is still loading
    if (authLoading) {
      return;
    }

    // Don't fetch if not authenticated
    if (!isAuthenticated) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);

      const response = await fetch(endpoint, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options?.headers,
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ error: 'Request failed' }));
        throw new Error(errorData.error || `Request failed with status ${response.status}`);
      }

      const result = await response.json();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [endpoint, isAuthenticated, authLoading]);

  return { data, loading, error, refetch: fetchData };
}

/**
 * Hook for making public API calls (no authentication required)
 */
function usePublicApiCall<T>(
  endpoint: string,
  options?: RequestInit
): UseApiCallResult<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(endpoint, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options?.headers,
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ error: 'Request failed' }));
        throw new Error(errorData.error || `Request failed with status ${response.status}`);
      }

      const result = await response.json();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [endpoint]);

  return { data, loading, error, refetch: fetchData };
}

// Pledge hooks
export function usePledges() {
  return useApiCall<any[]>('/api/pledges');
}

export function usePublicPledges() {
  return usePublicApiCall<any>('/api/pledges/public?sort_by=created_at&sort_order=desc&limit=20');
}

export function usePledge(id: number) {
  return useApiCall<any>(`/api/pledges/${id}`);
}

// User hooks
export function useUsers() {
  return useApiCall<any[]>('/api/users');
}

export function useUser(id: number) {
  return useApiCall<any>(`/api/users/${id}`);
}

export function useCurrentUser() {
  return useApiCall<any>('/api/users/me');
}
