'use client';

import { useState } from 'react';
import { Bars3Icon } from '@heroicons/react/24/outline';
import { useAuth } from '@/contexts/AuthContext';

interface HeaderProps {
  onMenuToggle: () => void;
}

export default function Header({ onMenuToggle }: HeaderProps) {
  const { isAuthenticated, user, login, logout } = useAuth();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string>('');

  const handleLogin = async () => {
    try {
      setIsLoading(true);
      setError('');
      await login();
    } catch (error) {
      console.error('Login failed:', error);
      setError('Failed to initiate login. Please try again.');
      setIsLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await logout();
    } catch (error) {
      console.error('Logout failed:', error);
    }
  };



  return (
    <>
      {/* Floating auth button in top right, aligned with sidebar header */}
      <div className="fixed top-2 right-4 z-50">
        {isAuthenticated ? (
          <div className="relative group">
            <button className="w-12 h-12 bg-whoop-black border-2 border-gray-800 rounded-full flex items-center justify-center hover:bg-gray-800 transition-all shadow-lg hover:shadow-xl">
              <span className="text-whoop-white text-base font-bold uppercase">
                {user?.name?.charAt(0) || user?.email?.charAt(0) || 'U'}
              </span>
            </button>

            {/* Dropdown menu on hover */}
            <div className="absolute right-0 mt-2 w-48 bg-whoop-black border-2 border-gray-800 rounded-lg shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200">
              <div className="py-1">
                <a
                  href="/settings"
                  className="block px-4 py-2 text-sm text-whoop-white hover:bg-gray-800 transition-colors"
                >
                  Settings
                </a>
                <button
                  onClick={handleLogout}
                  className="w-full text-left px-4 py-2 text-sm text-whoop-white hover:bg-gray-800 transition-colors"
                >
                  Sign out
                </button>
              </div>
            </div>
          </div>
        ) : (
          <button
            onClick={handleLogin}
            disabled={isLoading}
            className="group w-12 h-12 bg-whoop-black border-2 border-gray-800 rounded-full flex items-center justify-center hover:bg-gray-800 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg hover:shadow-xl overflow-hidden"
            title="Sign in with Whoop"
          >
            {isLoading ? (
              <svg className="animate-spin h-5 w-5 text-whoop-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
            ) : (
              <svg className="h-6 w-6 text-whoop-white transition-colors" width="28" height="28" viewBox="0 0 28 28" xmlns="http://www.w3.org/2000/svg">
                <path fillRule="evenodd" d="M17.5 9c0 1.14-.3 1.99-.79 2.54-.46.52-1.27.96-2.71.96s-2.25-.44-2.71-.96A3.74 3.74 0 0 1 10.5 9c0-1.14.3-1.99.79-2.54.46-.52 1.27-.96 2.71-.96s2.25.44 2.71.96c.5.55.79 1.4.79 2.54zM19 9c0 2.76-1.45 5-5 5s-5-2.24-5-5 1.45-5 5-5 5 2.24 5 5zm-8 8.5h6c2.04 0 3.1.5 3.76 1.1.69.63 1.11 1.55 1.5 2.8.13.42.04.95-.29 1.4-.33.46-.8.7-1.22.7H7.25c-.43 0-.89-.24-1.22-.7a1.61 1.61 0 0 1-.3-1.4 6.08 6.08 0 0 1 1.51-2.8c.65-.6 1.72-1.1 3.76-1.1zm6-1.5h-6c-4.6 0-5.88 2.33-6.7 4.96-.58 1.89.97 4.04 2.95 4.04h13.5c1.98 0 3.53-2.15 2.95-4.04C22.88 18.33 21.6 16 17 16z" fill="currentColor" />
              </svg>
            )}
          </button>
        )}
      </div>
    </>
  );
}
