'use client';

import { usePledges, useUsers } from '@/lib/client-hooks';
import {
  ChartBarIcon,
  UserGroupIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon
} from '@heroicons/react/24/outline';

interface Pledge {
  id: number;
  user_id: number;
  amount: string;
  task_description: string;
  evaluation_criterion: string;
  target_value: number;
  target_unit: string;
  deadline: string;
  status: string;
  created_at: string;
  updated_at: string;
}

interface User {
  id: number;
  username: string;
  email: string;
  whoop_connected: boolean;
  created_at: string;
  updated_at: string;
}

function ProgressBar({ value, max, color, label }: { value: number; max: number; color: string; label: string }) {
  const percentage = max > 0 ? Math.round((value / max) * 100) : 0;
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between items-center">
        <span className="text-sm text-gray-400">{label}</span>
        <span className="text-sm font-bold text-white">{value} <span className="text-gray-500 font-normal">({percentage}%)</span></span>
      </div>
      <div className="w-full h-3 bg-gray-900 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ease-out ${color}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}

function CompletionRateRing({ rate }: { rate: number }) {
  // SVG-based circular progress indicator
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (rate / 100) * circumference;

  // Determine color based on rate
  let colorClass = 'text-whoop-recovery-low';
  let strokeColor = '#FF0026';
  if (rate >= 66) {
    colorClass = 'text-whoop-recovery-high';
    strokeColor = '#16EC06';
  } else if (rate >= 33) {
    colorClass = 'text-whoop-recovery-medium';
    strokeColor = '#FFDE00';
  }

  return (
    <div className="flex flex-col items-center">
      <div className="relative w-36 h-36">
        <svg className="w-full h-full transform -rotate-90" viewBox="0 0 120 120">
          {/* Background circle */}
          <circle
            cx="60"
            cy="60"
            r={radius}
            fill="none"
            stroke="#1a1a2e"
            strokeWidth="8"
          />
          {/* Progress circle */}
          <circle
            cx="60"
            cy="60"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        {/* Center text */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-3xl font-bold ${colorClass}`}>{rate}%</span>
          <span className="text-xs text-gray-500 uppercase tracking-wider">completion</span>
        </div>
      </div>
    </div>
  );
}

function StatusDistributionBar({ active, completed, failed, total }: { active: number; completed: number; failed: number; total: number }) {
  if (total === 0) {
    return (
      <div className="w-full h-6 bg-gray-900 rounded-full overflow-hidden flex items-center justify-center">
        <span className="text-xs text-gray-600">No pledges</span>
      </div>
    );
  }

  const activePercent = (active / total) * 100;
  const completedPercent = (completed / total) * 100;
  const failedPercent = (failed / total) * 100;

  return (
    <div className="space-y-2">
      <div className="w-full h-6 bg-gray-900 rounded-full overflow-hidden flex">
        {completedPercent > 0 && (
          <div
            className="h-full bg-whoop-recovery-high transition-all duration-500"
            style={{ width: `${completedPercent}%` }}
            title={`Completed: ${completed} (${Math.round(completedPercent)}%)`}
          />
        )}
        {activePercent > 0 && (
          <div
            className="h-full bg-whoop-strain transition-all duration-500"
            style={{ width: `${activePercent}%` }}
            title={`Active: ${active} (${Math.round(activePercent)}%)`}
          />
        )}
        {failedPercent > 0 && (
          <div
            className="h-full bg-whoop-recovery-low transition-all duration-500"
            style={{ width: `${failedPercent}%` }}
            title={`Failed: ${failed} (${Math.round(failedPercent)}%)`}
          />
        )}
      </div>
      {/* Legend */}
      <div className="flex items-center gap-4 text-xs">
        <div className="flex items-center gap-1.5">
          <span className="inline-block w-2.5 h-2.5 rounded-full bg-whoop-recovery-high" />
          <span className="text-gray-400">Completed ({completed})</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="inline-block w-2.5 h-2.5 rounded-full bg-whoop-strain" />
          <span className="text-gray-400">Active ({active})</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="inline-block w-2.5 h-2.5 rounded-full bg-whoop-recovery-low" />
          <span className="text-gray-400">Failed ({failed})</span>
        </div>
      </div>
    </div>
  );
}

export default function AnalyticsPage() {
  const { data: pledgesData, loading: pledgesLoading, error: pledgesError } = usePledges();
  const { data: usersData, loading: usersLoading, error: usersError } = useUsers();

  if (pledgesLoading || usersLoading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Analytics</h1>
          <p className="text-gray-400">Loading analytics data...</p>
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

  if (pledgesError || usersError) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Analytics</h1>
          <p className="text-red-400">
            Error loading analytics: {pledgesError || usersError}
          </p>
        </div>
      </div>
    );
  }

  const pledges = pledgesData?.pledges || [];
  const users = usersData?.users || [];

  // Calculate analytics
  const totalPledges = pledges.length;
  const activePledges = pledges.filter((p: Pledge) => p.status === 'active').length;
  const completedPledges = pledges.filter((p: Pledge) => p.status === 'completed').length;
  const failedPledges = pledges.filter((p: Pledge) => p.status === 'failed').length;
  const totalUsers = users.length;
  const usersWithWhoop = users.filter((u: User) => u.whoop_connected).length;
  const completionRate = totalPledges > 0 ? Math.round((completedPledges / totalPledges) * 100) : 0;
  const averagePledgeAmount = totalPledges > 0
    ? Math.round(pledges.reduce((sum: number, p: Pledge) => sum + parseFloat(p.amount), 0) / totalPledges)
    : 0;

  const analytics = [
    { name: 'Total Pledges', value: totalPledges.toString(), icon: ChartBarIcon, color: 'text-whoop-teal' },
    { name: 'Active Pledges', value: activePledges.toString(), icon: ClockIcon, color: 'text-whoop-strain' },
    { name: 'Completed Pledges', value: completedPledges.toString(), icon: CheckCircleIcon, color: 'text-whoop-recovery-high' },
    { name: 'Failed Pledges', value: failedPledges.toString(), icon: XCircleIcon, color: 'text-whoop-recovery-low' },
    { name: 'Total Users', value: totalUsers.toString(), icon: UserGroupIcon, color: 'text-whoop-teal' },
    { name: 'Whoop Users', value: usersWithWhoop.toString(), icon: UserGroupIcon, color: 'text-whoop-strain' },
    { name: 'Completion Rate', value: `${completionRate}%`, icon: ChartBarIcon, color: 'text-whoop-recovery-high' },
    { name: 'Avg Pledge Amount', value: `$${averagePledgeAmount}`, icon: ChartBarIcon, color: 'text-whoop-teal' },
  ];

  const connectionRate = totalUsers > 0 ? Math.round((usersWithWhoop / totalUsers) * 100) : 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Analytics</h1>
        <p className="text-gray-400">View system-wide statistics and insights</p>
      </div>

      {/* Analytics Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {analytics.map((stat) => (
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

      {/* Detailed Analytics */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Pledge Status Distribution */}
        <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-semibold text-white mb-5">
              Pledge Status Distribution
            </h3>

            {/* Stacked horizontal bar */}
            <StatusDistributionBar
              active={activePledges}
              completed={completedPledges}
              failed={failedPledges}
              total={totalPledges}
            />

            {/* Individual bars */}
            <div className="mt-6 space-y-4">
              <ProgressBar
                value={activePledges}
                max={totalPledges}
                color="bg-whoop-strain"
                label="Active"
              />
              <ProgressBar
                value={completedPledges}
                max={totalPledges}
                color="bg-whoop-recovery-high"
                label="Completed"
              />
              <ProgressBar
                value={failedPledges}
                max={totalPledges}
                color="bg-whoop-recovery-low"
                label="Failed"
              />
            </div>
          </div>
        </div>

        {/* Completion Rate + User Statistics */}
        <div className="space-y-6">
          {/* Completion Rate Ring */}
          <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
            <div className="px-4 py-5 sm:p-6">
              <h3 className="text-lg font-semibold text-white mb-5">
                Overall Completion Rate
              </h3>
              <CompletionRateRing rate={completionRate} />
              <p className="text-center text-gray-500 text-sm mt-3">
                {completedPledges} of {totalPledges} pledges completed
              </p>
            </div>
          </div>

          {/* User Statistics */}
          <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
            <div className="px-4 py-5 sm:p-6">
              <h3 className="text-lg font-semibold text-white mb-5">
                User Statistics
              </h3>
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-400">Total Users</span>
                  <span className="text-sm font-bold text-white">{totalUsers}</span>
                </div>

                {/* Whoop Connection Bar */}
                <div className="space-y-1.5">
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-gray-400">Whoop Connected</span>
                    <span className="text-sm font-bold text-white">
                      {usersWithWhoop} <span className="text-gray-500 font-normal">({connectionRate}%)</span>
                    </span>
                  </div>
                  <div className="w-full h-3 bg-gray-900 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full bg-whoop-teal transition-all duration-500 ease-out"
                      style={{ width: `${connectionRate}%` }}
                    />
                  </div>
                </div>

                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-400">Not Connected</span>
                  <span className="text-sm font-bold text-white">{totalUsers - usersWithWhoop}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
