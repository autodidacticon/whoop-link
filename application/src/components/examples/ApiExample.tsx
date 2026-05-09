'use client';

import { usePledges, useUsers, useHealthCheck } from '@/lib/api-hooks';
import { useState } from 'react';

export default function ApiExample() {
  const { data: pledges, loading: pledgesLoading, error: pledgesError } = usePledges();
  const { data: users, loading: usersLoading, error: usersError } = useUsers();
  const { data: health, loading: healthLoading, error: healthError } = useHealthCheck();

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white">API Client Test</h2>
      
      {/* Health Check */}
      <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">System Health</h3>
        {healthLoading && <p className="text-gray-500">Checking system health...</p>}
        {healthError && <p className="text-red-500">Error: {healthError}</p>}
        {health && (
          <div className="text-sm text-gray-600 dark:text-gray-300">
            <p>Status: {health.status}</p>
            <p>Version: {health.version}</p>
          </div>
        )}
      </div>

      {/* Pledges */}
      <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">Pledges</h3>
        {pledgesLoading && <p className="text-gray-500">Loading pledges...</p>}
        {pledgesError && <p className="text-red-500">Error: {pledgesError}</p>}
        {pledges && (
          <div className="text-sm text-gray-600 dark:text-gray-300">
            <p>Total pledges: {pledges.data?.length || 0}</p>
            {pledges.data?.slice(0, 3).map((pledge) => (
              <div key={pledge.id} className="mt-2 p-2 bg-gray-50 dark:bg-gray-700 rounded">
                <p>Task: {pledge.task}</p>
                <p>Amount: ${pledge.amount}</p>
                <p>Status: {pledge.status}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Users */}
      <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">Users</h3>
        {usersLoading && <p className="text-gray-500">Loading users...</p>}
        {usersError && <p className="text-red-500">Error: {usersError}</p>}
        {users && (
          <div className="text-sm text-gray-600 dark:text-gray-300">
            <p>Total users: {users.data?.length || 0}</p>
            {users.data?.slice(0, 3).map((user) => (
              <div key={user.id} className="mt-2 p-2 bg-gray-50 dark:bg-gray-700 rounded">
                <p>Name: {user.name}</p>
                <p>Email: {user.email}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
