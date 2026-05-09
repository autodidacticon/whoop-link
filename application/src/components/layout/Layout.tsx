'use client';

import { useState, useRef, useEffect } from 'react';
import { SessionProvider } from 'next-auth/react';
import Sidebar from './Sidebar';
import Header from './Header';
import { AuthProvider, useAuth } from '@/contexts/AuthContext';

interface LayoutProps {
  children: React.ReactNode;
}

function LayoutInner({ children }: LayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { isAuthenticated, isLoading } = useAuth();
  const [isTransitioning, setIsTransitioning] = useState(false);
  const wasAuthenticatedRef = useRef(false);

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  useEffect(() => {
    if (isAuthenticated && !wasAuthenticatedRef.current && !isLoading) {
      setIsTransitioning(true);
    }
    wasAuthenticatedRef.current = isAuthenticated;
  }, [isAuthenticated, isLoading]);

  // Show children directly (no sidebar/header) when unauthenticated
  if (!isAuthenticated && !isLoading) {
    return (
      <div className="min-h-screen bg-whoop-black">
        {children}
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-whoop-gradient flex">
      <Sidebar isOpen={sidebarOpen} onToggle={toggleSidebar} />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile menu button */}
        <button
          onClick={toggleSidebar}
          className="lg:hidden fixed top-4 left-4 z-40 p-2 rounded-md text-gray-400 hover:text-whoop-white hover:bg-gray-800"
        >
          <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        {/* Floating auth button */}
        <Header onMenuToggle={toggleSidebar} />

        <main className="flex-1 p-6">
          {children}
        </main>
      </div>

      {/* Slide-down curtain after login */}
      {isTransitioning && (
        <div
          className="fixed inset-0 z-[100] bg-whoop-black animate-slide-down-out"
          onAnimationEnd={() => setIsTransitioning(false)}
        />
      )}
    </div>
  );
}

export default function Layout({ children }: LayoutProps) {
  return (
    <SessionProvider>
      <AuthProvider>
        <LayoutInner>{children}</LayoutInner>
      </AuthProvider>
    </SessionProvider>
  );
}
