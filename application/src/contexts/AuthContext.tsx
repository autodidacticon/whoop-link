'use client';

import React, { createContext, useContext, ReactNode, useEffect, useRef, useState } from 'react';
import { useSession, signIn as nextAuthSignIn, signOut as nextAuthSignOut } from 'next-auth/react';
import SessionExpiryBanner from '@/components/SessionExpiryModal';

interface User {
  id: string;
  email: string;
  name?: string;
  image?: string | null;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: () => Promise<void>;
  logout: () => Promise<void>;
  accessToken?: string;
  refreshToken?: string;
  expiresAt?: number;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const { data: session, status, update } = useSession();
  const isLoading = status === 'loading';
  const popupRef = useRef<Window | null>(null);

  // Session expiry state
  const [showExpiryBanner, setShowExpiryBanner] = useState(false);
  const [secondsRemaining, setSecondsRemaining] = useState(0);
  const expiryCheckIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const loggingOutRef = useRef(false);

  // Check token expiry
  useEffect(() => {
    if (!session?.expiresAt || !session.accessToken) {
      if (expiryCheckIntervalRef.current) {
        clearInterval(expiryCheckIntervalRef.current);
        expiryCheckIntervalRef.current = null;
      }
      setShowExpiryBanner(false);
      return;
    }

    const checkExpiry = async () => {
      const now = Math.floor(Date.now() / 1000);
      const timeUntilExpiry = (session.expiresAt || 0) - now;

      // Show banner when within 30 seconds of expiry
      if (timeUntilExpiry <= 30 && timeUntilExpiry > 0) {
        setSecondsRemaining(timeUntilExpiry);
        setShowExpiryBanner(true);
      } else {
        setShowExpiryBanner(false);
      }

      // Auto-logout when expired
      if (timeUntilExpiry <= 0 && !loggingOutRef.current) {
        loggingOutRef.current = true;
        console.log('[Auth] Token expired, logging out automatically');
        if (expiryCheckIntervalRef.current) {
          clearInterval(expiryCheckIntervalRef.current);
        }
        await nextAuthSignOut({ callbackUrl: '/' });
      }
    };

    checkExpiry();
    expiryCheckIntervalRef.current = setInterval(checkExpiry, 1000);

    return () => {
      if (expiryCheckIntervalRef.current) {
        clearInterval(expiryCheckIntervalRef.current);
      }
    };
  }, [session?.expiresAt, session?.accessToken]);

  useEffect(() => {
    // Listen for authentication success from popup
    const handleMessage = async (event: MessageEvent) => {
      if (event.origin !== window.location.origin) return;

      if (event.data?.type === 'WHOOP_AUTH_SUCCESS') {
        console.log('[Auth] Received auth success from popup');

        if (popupRef.current && !popupRef.current.closed) {
          popupRef.current.close();
        }

        await update();
        loggingOutRef.current = false;
      }
    };

    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [update]);

  const login = async () => {
    const callbackUrl = '/auth/callback';
    const signInUrl = `/api/auth/signin/whoop?callbackUrl=${encodeURIComponent(callbackUrl)}`;

    const width = 500;
    const height = 700;
    const left = window.screenX + (window.outerWidth - width) / 2;
    const top = window.screenY + (window.outerHeight - height) / 2;

    popupRef.current = window.open(
      signInUrl,
      'Whoop Login',
      `width=${width},height=${height},left=${left},top=${top},popup=1,scrollbars=1`
    );

    if (!popupRef.current) {
      console.log('[Auth] Popup blocked, falling back to redirect');
      nextAuthSignIn('whoop', { callbackUrl: '/' });
      return;
    }

    const pollTimer = setInterval(() => {
      if (popupRef.current && popupRef.current.closed) {
        clearInterval(pollTimer);
        console.log('[Auth] Popup closed');
      }
    }, 500);
  };

  const logout = async () => {
    await nextAuthSignOut({ callbackUrl: '/' });
  };

  const refreshSession = async () => {
    console.log('[Auth] Refreshing session...');
    try {
      await update();
      console.log('[Auth] Session refreshed successfully');
    } catch (error) {
      console.error('[Auth] Failed to refresh session:', error);
      await logout();
    }
  };

  const value: AuthContextType = {
    user: session?.user ? {
      id: session.user.id,
      email: session.user.email || '',
      name: session.user.name || undefined,
      image: session.user.image,
    } : null,
    isAuthenticated: !!session?.user,
    isLoading,
    login,
    logout,
    accessToken: session?.accessToken,
    refreshToken: session?.refreshToken,
    expiresAt: session?.expiresAt,
    refreshSession,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
      <SessionExpiryBanner
        isOpen={showExpiryBanner}
        secondsRemaining={secondsRemaining}
      />
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
