'use client';

import { useState } from 'react';
import {
  ListBulletIcon,
  ChartBarIcon,
  PlusIcon,
  SignalIcon,
  SignalSlashIcon,
} from '@heroicons/react/24/outline';
import { usePledges, useCurrentUser } from '@/lib/client-hooks';
import { useAuth } from '@/contexts/AuthContext';
import Link from 'next/link';
import Image from 'next/image';
import ActivityTimeline from '@/components/dashboard/ActivityTimeline';
import ProgressCharts from '@/components/dashboard/ProgressCharts';

interface Pledge {
  id: number;
  user_id: number;
  amount: string;
  task_description: string;
  taskDescription?: string;
  task?: string;
  evaluation_criterion: string;
  target_value: number;
  target_unit: string;
  deadline: string;
  status: string;
  created_at: string;
  updated_at: string;
}

function SplashPage() {
  const { login } = useAuth();
  const [isLoading, setIsLoading] = useState(false);

  const handleLogin = async () => {
    try {
      setIsLoading(true);
      await login();
    } catch {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-6">
      {/* Logo + Title */}
      <div className="flex items-center gap-4 mb-8">
        <Image
          src="/whoop/Wordmark/WHOOP Logo White.svg"
          alt="WHOOP"
          width={180}
          height={43}
          priority
        />
        <span className="text-whoop-white text-4xl font-bold tracking-whoop-headline uppercase">
          Pledge
        </span>
      </div>

      {/* Description */}
      <p className="text-gray-400 text-lg text-center max-w-md mb-12 font-semibold">
        Put money behind your fitness goals. Connect your WHOOP, set a target, and let your data hold you accountable.
      </p>

      {/* Login Button */}
      <button
        onClick={handleLogin}
        disabled={isLoading}
        className="flex items-center gap-3 px-8 py-4 bg-whoop-black border-2 border-whoop-teal text-whoop-teal font-bold uppercase tracking-wider text-sm rounded-lg hover:bg-whoop-teal hover:text-whoop-black transition-all disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {isLoading ? (
          <svg className="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
        ) : (
          <Image
            src="/whoop/Circle/WHOOP Circle White.svg"
            alt=""
            width={24}
            height={24}
          />
        )}
        Sign in with WHOOP
      </button>
    </div>
  );
}

export default function Dashboard() {
  const { isAuthenticated, accessToken } = useAuth();

  // Call API hooks - they will handle authentication checks internally
  const { data: pledgesData, loading: pledgesLoading, error: pledgesError } = usePledges();
  const { data: currentUser, loading: userLoading, error: userError } = useCurrentUser();

  // Calculate stats from API data
  // Handle both array and object responses
  const pledges = Array.isArray(pledgesData) ? pledgesData : (pledgesData?.pledges || []);

  // Filter pledges to only show the current user's pledges when authenticated
  const myPledges = currentUser?.id
    ? pledges.filter((pledge: Pledge) => pledge.user_id === currentUser.id)
    : pledges;

  const activePledges = myPledges.filter((pledge: Pledge) => pledge.status === 'active').length;
  const completedPledges = myPledges.filter((pledge: Pledge) => pledge.status === 'completed').length;
  const failedPledges = myPledges.filter((pledge: Pledge) => pledge.status === 'failed').length;
  const totalPledges = myPledges.length;
  const successRate = totalPledges > 0
    ? Math.round((completedPledges / totalPledges) * 100)
    : 0;

  const stats = [
    { name: 'Active Pledges', value: activePledges.toString(), icon: ListBulletIcon, color: 'text-whoop-strain' },
    { name: 'Completed', value: completedPledges.toString(), icon: ChartBarIcon, color: 'text-whoop-recovery-high' },
    { name: 'Failed', value: failedPledges.toString(), icon: ChartBarIcon, color: 'text-whoop-recovery-low' },
    { name: 'Success Rate', value: `${successRate}%`, icon: ChartBarIcon, color: 'text-whoop-teal' },
  ];

  const recentPledges = myPledges.slice(0, 5);

  // Splash page for unauthenticated users
  if (!isAuthenticated) {
    return <SplashPage />;
  }

  // Show loading state
  if (pledgesLoading || userLoading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Dashboard</h1>
          <p className="text-gray-400">Loading dashboard data...</p>
        </div>
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg animate-pulse">
              <div className="p-5">
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <div className="h-6 w-6 bg-gray-800 rounded"></div>
                  </div>
                  <div className="ml-5 w-0 flex-1">
                    <div className="h-4 bg-gray-800 rounded mb-2"></div>
                    <div className="h-6 bg-gray-800 rounded w-1/2"></div>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Show error state
  if (pledgesError || userError) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Dashboard</h1>
          <p className="text-red-400">
            Error loading dashboard data: {pledgesError || userError}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">

      {/* Whoop Connection Status + Quick Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">My Dashboard</h1>
          <p className="text-gray-400">Your personal pledge statistics</p>
        </div>
        <div className="flex items-center gap-3">
          {/* Whoop Connection Indicator */}
          <div className={`flex items-center gap-2 px-3 py-2 rounded-lg border ${
            currentUser?.whoop_connected
              ? 'border-whoop-teal/30 bg-whoop-teal/10'
              : 'border-gray-700 bg-gray-900'
          }`}>
            {currentUser?.whoop_connected ? (
              <>
                <SignalIcon className="h-4 w-4 text-whoop-teal" />
                <span className="text-xs font-semibold text-whoop-teal uppercase tracking-wider">Whoop Connected</span>
              </>
            ) : (
              <>
                <SignalSlashIcon className="h-4 w-4 text-gray-500" />
                <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Whoop Not Connected</span>
              </>
            )}
          </div>

          {/* Create Pledge Quick Action */}
          <Link
            href="/pledges/create"
            className="flex items-center gap-2 px-4 py-2 bg-black border-2 border-whoop-teal text-whoop-teal font-bold uppercase tracking-wider text-xs rounded-lg hover:bg-whoop-teal/10 transition-colors"
          >
            <PlusIcon className="h-4 w-4" />
            Create Pledge
          </Link>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <div
            key={stat.name}
            className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg"
          >
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <stat.icon className={`h-6 w-6 ${stat.color}`} />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-semibold text-gray-400 truncate">
                      {stat.name}
                    </dt>
                    <dd className="text-2xl font-bold text-white">
                      {stat.value}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Progress Charts */}
      <ProgressCharts pledges={myPledges} />

      {/* Activity Timeline + Recent Pledges */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

      {/* Activity Timeline */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg lg:col-span-1">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-semibold text-white mb-5">
            Recent Activity
          </h3>
          <ActivityTimeline pledges={myPledges} maxItems={8} />
        </div>
      </div>

      {/* Recent Pledges */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg lg:col-span-2">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center justify-between mb-5">
            <h3 className="text-lg font-semibold text-white">
              My Recent Pledges
            </h3>
            <Link
              href="/pledges"
              className="text-xs font-semibold text-whoop-teal hover:text-whoop-teal/80 uppercase tracking-wider transition-colors"
            >
              View All
            </Link>
          </div>
          <div>
            {recentPledges.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-gray-500 mb-4">You have not created any pledges yet.</p>
                <Link
                  href="/pledges/create"
                  className="inline-flex items-center gap-2 px-4 py-2 bg-black border border-whoop-teal text-whoop-teal font-semibold rounded-md hover:bg-whoop-teal/10 transition-colors"
                >
                  <PlusIcon className="h-4 w-4" />
                  Create Your First Pledge
                </Link>
              </div>
            ) : (
              <div className="overflow-hidden">
                <table className="min-w-full divide-y divide-gray-800">
                  <thead>
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                        Task
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                        Amount
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                        Deadline
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800">
                    {recentPledges.map((pledge: Pledge) => (
                      <tr key={pledge.id} className="hover:bg-gray-900/50 transition-colors">
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-white">
                          {pledge.task_description || pledge.taskDescription || pledge.task}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300 font-bold">
                          ${parseFloat(pledge.amount).toFixed(2)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-400">
                          {new Date(pledge.deadline).toLocaleDateString()}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className={`inline-flex px-2 py-1 text-xs font-bold uppercase tracking-wider rounded ${
                            pledge.status === 'active'
                              ? 'bg-whoop-strain/20 text-whoop-strain'
                              : pledge.status === 'completed'
                              ? 'bg-whoop-recovery-high/20 text-whoop-recovery-high'
                              : pledge.status === 'failed'
                              ? 'bg-whoop-recovery-low/20 text-whoop-recovery-low'
                              : 'bg-gray-800 text-gray-400'
                          }`}>
                            {pledge.status.charAt(0).toUpperCase() + pledge.status.slice(1)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>

      </div>{/* end grid */}
    </div>
  );
}
