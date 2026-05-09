'use client';

import { ClockIcon } from '@heroicons/react/24/outline';

interface SessionExpiryBannerProps {
  isOpen: boolean;
  secondsRemaining: number;
}

export default function SessionExpiryBanner({
  isOpen,
  secondsRemaining,
}: SessionExpiryBannerProps) {
  if (!isOpen || secondsRemaining <= 0) return null;

  return (
    <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 animate-in fade-in slide-in-from-top-2 duration-300">
      <div className="flex items-center gap-3 px-5 py-3 bg-whoop-black border border-gray-700 rounded-lg shadow-2xl">
        <ClockIcon className="h-5 w-5 text-yellow-500 shrink-0" />
        <p className="text-sm text-gray-300">
          Session expires in{' '}
          <span className="text-whoop-teal font-bold">{secondsRemaining}s</span>
          {' '}&mdash; you will be logged out automatically.
        </p>
      </div>
    </div>
  );
}
