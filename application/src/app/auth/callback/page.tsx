'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useSession } from 'next-auth/react';

export default function AuthCallbackPage() {
  const router = useRouter();
  const { data: session, status } = useSession();

  useEffect(() => {
    if (status === 'loading') return;

    // Check if we're in a popup window
    const isPopup = window.opener && !window.opener.closed;

    if (isPopup && session) {
      // Send success message to parent window
      window.opener.postMessage(
        { type: 'WHOOP_AUTH_SUCCESS' },
        window.location.origin
      );

      // Close the popup after a short delay
      setTimeout(() => {
        window.close();
      }, 500);
    } else if (!isPopup) {
      // If not a popup, redirect to home
      router.push('/');
    } else if (!session) {
      // If no session and in popup, close it
      window.close();
    }
  }, [session, status, router]);

  return (
    <div className="min-h-screen bg-whoop-gradient flex items-center justify-center">
      <div className="max-w-md w-full bg-whoop-black shadow-lg rounded-lg p-8 border border-gray-800">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-whoop-teal mb-4"></div>
          <h1 className="text-xl font-bold text-whoop-white mb-2">
            Completing sign in...
          </h1>
          <p className="text-gray-400 text-sm">
            Please wait while we complete your authentication.
          </p>
        </div>
      </div>
    </div>
  );
}
