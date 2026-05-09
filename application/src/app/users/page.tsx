'use client';

import { useUsers, useUser } from '@/lib/client-hooks';
import { MagnifyingGlassIcon, ChevronUpDownIcon, XMarkIcon } from '@heroicons/react/24/outline';
import { useState, useMemo } from 'react';

interface UserPledgeStats {
  total_pledges: number;
  completed_pledges: number;
  failed_pledges: number;
  active_pledges: number;
  completion_rate: number;
  total_amount_pledged: string;
  total_amount_lost: string;
}

interface UserDetail {
  id: number;
  username: string;
  email: string;
  whoop_connected: boolean;
  created_at: string;
  updated_at: string;
  pledge_stats?: UserPledgeStats;
}

type SortField = 'username' | 'created_at' | 'whoop_connected';
type SortOrder = 'asc' | 'desc';

function UserProfileModal({ userId, onClose }: { userId: number; onClose: () => void }) {
  const { data: userData, loading, error } = useUser(userId);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="fixed inset-0 bg-black/70" onClick={onClose} />
      <div className="relative bg-whoop-black border border-gray-800 rounded-lg shadow-xl w-full max-w-md mx-4 p-6 z-10">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-whoop-teal transition-colors"
        >
          <XMarkIcon className="h-5 w-5" />
        </button>

        {loading && (
          <div className="animate-pulse space-y-4 py-4">
            <div className="flex items-center gap-4">
              <div className="h-16 w-16 bg-gray-800 rounded-full" />
              <div className="space-y-2 flex-1">
                <div className="h-5 bg-gray-800 rounded w-1/2" />
                <div className="h-4 bg-gray-800 rounded w-3/4" />
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="text-center py-8">
            <p className="text-red-400 text-sm">Failed to load user profile</p>
          </div>
        )}

        {userData && !loading && (
          <div className="space-y-5">
            <div className="flex items-center gap-4">
              <div className="h-16 w-16 bg-whoop-teal/20 rounded-full flex items-center justify-center flex-shrink-0">
                <span className="text-whoop-teal text-2xl font-bold">
                  {userData.username?.charAt(0).toUpperCase()}
                </span>
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">{userData.username}</h2>
                <p className="text-gray-400 text-sm">{userData.email}</p>
              </div>
            </div>

            <div className="border-t border-gray-800 pt-4 space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-gray-400 text-sm">Whoop Status</span>
                <span className={`text-sm font-semibold ${userData.whoop_connected ? 'text-whoop-teal' : 'text-gray-500'}`}>
                  {userData.whoop_connected ? 'Connected' : 'Not Connected'}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-400 text-sm">Joined</span>
                <span className="text-white text-sm font-semibold">
                  {new Date(userData.created_at).toLocaleDateString('en-US', {
                    month: 'short', day: 'numeric', year: 'numeric'
                  })}
                </span>
              </div>
            </div>

            {userData.pledge_stats && (
              <div className="border-t border-gray-800 pt-4">
                <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">Pledge Statistics</h3>
                <div className="grid grid-cols-2 gap-3">
                  <div className="bg-gray-900 rounded-lg p-3 text-center">
                    <p className="text-2xl font-bold text-white">{userData.pledge_stats.total_pledges}</p>
                    <p className="text-xs text-gray-400 mt-1">Total</p>
                  </div>
                  <div className="bg-gray-900 rounded-lg p-3 text-center">
                    <p className="text-2xl font-bold text-whoop-teal">
                      {Math.round(userData.pledge_stats.completion_rate * 100)}%
                    </p>
                    <p className="text-xs text-gray-400 mt-1">Completion</p>
                  </div>
                  <div className="bg-gray-900 rounded-lg p-3 text-center">
                    <p className="text-2xl font-bold text-whoop-recovery-high">{userData.pledge_stats.completed_pledges}</p>
                    <p className="text-xs text-gray-400 mt-1">Completed</p>
                  </div>
                  <div className="bg-gray-900 rounded-lg p-3 text-center">
                    <p className="text-2xl font-bold text-whoop-recovery-low">{userData.pledge_stats.failed_pledges}</p>
                    <p className="text-xs text-gray-400 mt-1">Failed</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default function UsersPage() {
  const { data: usersData, loading, error, refetch } = useUsers();
  const [searchTerm, setSearchTerm] = useState('');
  const [sortField, setSortField] = useState<SortField>('username');
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc');
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);

  const allUsers = usersData?.users || [];

  // Filter users by search term (username or email)
  const filteredAndSortedUsers = useMemo(() => {
    let result = allUsers;

    // Filter by search term
    if (searchTerm.trim()) {
      const term = searchTerm.toLowerCase();
      result = result.filter((user: UserDetail) =>
        user.username?.toLowerCase().includes(term) ||
        user.email?.toLowerCase().includes(term)
      );
    }

    // Sort users
    result = [...result].sort((a: UserDetail, b: UserDetail) => {
      let comparison = 0;

      switch (sortField) {
        case 'username':
          comparison = (a.username || '').localeCompare(b.username || '');
          break;
        case 'created_at':
          comparison = new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
          break;
        case 'whoop_connected':
          comparison = (a.whoop_connected === b.whoop_connected) ? 0 : a.whoop_connected ? -1 : 1;
          break;
      }

      return sortOrder === 'asc' ? comparison : -comparison;
    });

    return result;
  }, [allUsers, searchTerm, sortField, sortOrder]);

  const handleSortChange = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(prev => prev === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortOrder('asc');
    }
  };

  const sortButtonClass = (field: SortField) =>
    `px-3 py-1.5 text-xs font-semibold uppercase tracking-wider rounded-md border transition-colors ${
      sortField === field
        ? 'border-whoop-teal text-whoop-teal bg-whoop-teal/10'
        : 'border-gray-700 text-gray-400 hover:border-gray-500 hover:text-gray-300'
    }`;

  if (loading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Users</h1>
          <p className="text-gray-400">Loading users...</p>
        </div>
        <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
          <div className="px-4 py-5 sm:p-6">
            <div className="animate-pulse space-y-4">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="flex items-center space-x-4">
                  <div className="h-10 w-10 bg-gray-800 rounded-full"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-gray-800 rounded w-1/4"></div>
                    <div className="h-3 bg-gray-800 rounded w-1/2"></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Users</h1>
          <p className="text-red-400">Error loading users: {error}</p>
        </div>
        <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
          <div className="px-4 py-5 sm:p-6">
            <button
              onClick={() => refetch()}
              className="px-4 py-2 bg-black border border-whoop-teal text-whoop-teal font-semibold rounded-md hover:bg-whoop-teal/10 transition-colors"
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold uppercase tracking-wider text-white">Users</h1>
        <p className="text-gray-400">View user statistics and profiles</p>
      </div>

      {/* Search and Sort Controls */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
        <div className="px-4 py-5 sm:p-6 space-y-4">
          {/* Search */}
          <div className="flex-1 max-w-lg">
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <MagnifyingGlassIcon className="h-5 w-5 text-gray-500" />
              </div>
              <input
                type="text"
                placeholder="Search by username or email..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="block w-full pl-10 pr-3 py-2 border border-gray-800 rounded-md bg-black text-white placeholder-gray-500 focus:outline-none focus:border-whoop-teal"
              />
            </div>
          </div>

          {/* Sort Controls */}
          <div className="flex items-center gap-2 flex-wrap">
            <ChevronUpDownIcon className="h-4 w-4 text-gray-500" />
            <span className="text-xs text-gray-500 uppercase tracking-wider mr-1">Sort by:</span>
            <button
              onClick={() => handleSortChange('username')}
              className={sortButtonClass('username')}
            >
              Username {sortField === 'username' && (sortOrder === 'asc' ? '\u2191' : '\u2193')}
            </button>
            <button
              onClick={() => handleSortChange('created_at')}
              className={sortButtonClass('created_at')}
            >
              Join Date {sortField === 'created_at' && (sortOrder === 'asc' ? '\u2191' : '\u2193')}
            </button>
            <button
              onClick={() => handleSortChange('whoop_connected')}
              className={sortButtonClass('whoop_connected')}
            >
              Whoop Status {sortField === 'whoop_connected' && (sortOrder === 'asc' ? '\u2191' : '\u2193')}
            </button>
          </div>
        </div>
      </div>

      {/* Users List */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
        <div className="px-4 py-5 sm:p-6">
          {filteredAndSortedUsers.length === 0 ? (
            <div className="text-center py-12">
              <div className="mx-auto h-12 w-12 text-gray-500">
                <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z" />
                </svg>
              </div>
              <h3 className="mt-2 text-sm font-semibold text-white">
                {searchTerm ? 'No users found' : 'No users'}
              </h3>
              <p className="mt-1 text-sm text-gray-400">
                {searchTerm ? 'Try adjusting your search terms.' : 'No users have been added yet.'}
              </p>
            </div>
          ) : (
            <>
              <p className="text-xs text-gray-500 mb-4">
                Showing {filteredAndSortedUsers.length} of {allUsers.length} users
              </p>
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {filteredAndSortedUsers.map((user: UserDetail) => (
                  <div key={user.id} className="bg-black border border-gray-800 rounded-lg p-6 hover:border-gray-700 transition-colors">
                    <div className="flex items-center">
                      <div className="flex-shrink-0">
                        <div className="h-12 w-12 bg-whoop-teal/20 rounded-full flex items-center justify-center">
                          <span className="text-whoop-teal text-lg font-bold">
                            {user.username.charAt(0).toUpperCase()}
                          </span>
                        </div>
                      </div>
                      <div className="ml-4 flex-1 min-w-0">
                        <h3 className="text-lg font-semibold text-white truncate">
                          {user.username}
                        </h3>
                        <p className="text-sm text-gray-400 truncate">
                          {user.email}
                        </p>
                        {user.whoop_connected ? (
                          <p className="text-xs text-whoop-teal mt-1 flex items-center gap-1">
                            <span className="inline-block w-1.5 h-1.5 rounded-full bg-whoop-teal" />
                            Whoop Connected
                          </p>
                        ) : (
                          <p className="text-xs text-gray-600 mt-1 flex items-center gap-1">
                            <span className="inline-block w-1.5 h-1.5 rounded-full bg-gray-600" />
                            Not Connected
                          </p>
                        )}
                      </div>
                    </div>

                    {/* Pledge Stats */}
                    {user.pledge_stats && (
                      <div className="mt-4 grid grid-cols-3 gap-2">
                        <div className="text-center bg-gray-900 rounded p-2">
                          <p className="text-sm font-bold text-white">{user.pledge_stats.total_pledges}</p>
                          <p className="text-xs text-gray-500">Pledges</p>
                        </div>
                        <div className="text-center bg-gray-900 rounded p-2">
                          <p className="text-sm font-bold text-whoop-recovery-high">{user.pledge_stats.completed_pledges}</p>
                          <p className="text-xs text-gray-500">Done</p>
                        </div>
                        <div className="text-center bg-gray-900 rounded p-2">
                          <p className="text-sm font-bold text-whoop-teal">
                            {Math.round(user.pledge_stats.completion_rate * 100)}%
                          </p>
                          <p className="text-xs text-gray-500">Rate</p>
                        </div>
                      </div>
                    )}

                    <div className="mt-4 flex justify-between items-center text-sm text-gray-500">
                      <span>Joined: {new Date(user.created_at).toLocaleDateString()}</span>
                      <button
                        onClick={() => setSelectedUserId(user.id)}
                        className="text-whoop-teal hover:text-whoop-teal/80 font-semibold transition-colors"
                      >
                        View Profile
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* User Profile Modal */}
      {selectedUserId !== null && (
        <UserProfileModal
          userId={selectedUserId}
          onClose={() => setSelectedUserId(null)}
        />
      )}
    </div>
  );
}
