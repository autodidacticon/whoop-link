'use client';

import { useState, useEffect, useMemo } from 'react';
import {
    AuthenticationApiFactory,
    Configuration,
    PledgesApi,
    PledgesApiFactory,
    SystemApiFactory,
    UsersApiFactory
} from "@/lib/pledge-rest-api-client";
import {UsersApi} from "@/lib/pledge-rest-api-client";
import {SystemApi} from "@/lib/pledge-rest-api-client";
import type { Pledge, PledgeCreate, PledgeUpdate, User, UserDetail } from '@/lib/pledge-rest-api-client';
import { useAuth } from '@/contexts/AuthContext';

// Helper function to create authenticated configuration
function createConfig(accessToken?: string): Configuration {
  return new Configuration({
    basePath: process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/v1",
    accessToken: accessToken,
  });
}

// Helper hook to get API instances with authentication
function useAuthenticatedApis() {
  const { accessToken } = useAuth();

  return useMemo(() => ({
    pledgesApi: PledgesApiFactory(createConfig(accessToken)),
    usersApi: UsersApiFactory(createConfig(accessToken)),
    systemApi: SystemApiFactory(createConfig(accessToken)),
    authApi: AuthenticationApiFactory(createConfig(accessToken)),
  }), [accessToken]);
}

// Generic hook for API calls
export function useApiCall<T>(
  apiCall: () => Promise<T>,
  dependencies: any[] = []
) {
  const { accessToken, isLoading: authLoading } = useAuth();
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    // Don't fetch if auth is still loading or if we don't have a token yet
    if (authLoading || !accessToken) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const result = await apiCall();
      setData(result);
    } catch (err: any) {
      setError(err.message || 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [apiCall, accessToken, authLoading, ...dependencies]);

  return { data, loading, error, refetch: fetchData };
}

// Authentication hooks
export function useInitiateWhoopAuth() {
  const { authApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => authApi.initiateWhoopAuth({
      redirectUri: process.env.NEXT_PUBLIC_WHOOP_REDIRECT_URI || "http://localhost:8000/v1/auth/whoop/callback",
      state: "login_state"
    }), [authApi]);
  return useApiCall(apiCall);
}

// Pledges hooks
export function usePledges() {
  const { pledgesApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => pledgesApi.listPledges(), [pledgesApi]);
  return useApiCall(apiCall);
}

export function usePledgeByUserId(id: number) {
  const { pledgesApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => pledgesApi.listPledges({
      userId: id,
  }), [pledgesApi, id]);
  return useApiCall(apiCall, [id]);
}

export function usePledge(id: number) {
  const { pledgesApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => pledgesApi.getPledgeById({
      pledgeId: id,
  }), [pledgesApi, id]);
  return useApiCall(apiCall, [id]);
}

export function useCreatePledge() {
  const { pledgesApi } = useAuthenticatedApis();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const createPledge = async (pledgeData: PledgeCreate) => {
    try {
      setLoading(true);
      setError(null);
      const result = await pledgesApi.createPledge({
          pledgeCreate: pledgeData,
      });
      return result;
    } catch (err: any) {
      setError(err.message || 'Failed to create pledge');
      throw err;
    } finally {
      setLoading(false);
    }
  };

  return { createPledge, loading, error };
}

export function useUpdatePledge() {
  const { pledgesApi } = useAuthenticatedApis();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const updatePledge = async (id: number, updateData: PledgeUpdate) => {
    try {
      setLoading(true);
      setError(null);
      const result = await pledgesApi.updatePledge({
          pledgeId: id,
          pledgeUpdate: updateData,
      });
      return result;
    } catch (err: any) {
      setError(err.message || 'Failed to update pledge');
      throw err;
    } finally {
      setLoading(false);
    }
  };

  return { updatePledge, loading, error };
}

// Users hooks
export function useUsers() {
  const { usersApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => usersApi.listUsers(), [usersApi]);
  return useApiCall(apiCall);
}

export function useUser(id: string) {
  const { usersApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => usersApi.getUserById(id), [usersApi, id]);
  return useApiCall(apiCall, [id]);
}

// Note: getUserPledgeStats method not available in current API
// export function useUserStats(id: string) {
//   return useApiCall(() => usersApi.getUserPledgeStats(id), [id]);
// }

// System hooks
export function useHealthCheck() {
  const { systemApi } = useAuthenticatedApis();
  const apiCall = useMemo(() => () => systemApi.healthCheck(), [systemApi]);
  return useApiCall(apiCall);
}
