'use client';

import { useState, useEffect } from 'react';
import {
  FunnelIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  XMarkIcon,
  ArrowUpIcon,
  ArrowDownIcon
} from '@heroicons/react/24/outline';
import Link from 'next/link';
import { useAuth } from '@/contexts/AuthContext';

interface EvaluationPresetOption {
  id: string;
  label: string;
}

interface Pledge {
  id: number;
  user_id: number;
  amount: string;
  task_description: string;
  taskDescription?: string;
  task?: string;
  evaluation_criterion: string;
  evaluationCriterion?: string;
  target_value: number;
  target_unit: string;
  deadline: string;
  status: string;
  created_at: string;
  updated_at: string;
}

interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

interface PledgeListResponse {
  pledges: Pledge[];
  pagination: PaginationInfo;
}

type SortField = 'created_at' | 'deadline' | 'amount' | 'status';
type SortOrder = 'asc' | 'desc';

export default function PledgesPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  // State management
  const [pledgesData, setPledgesData] = useState<PledgeListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [criterionFilter, setCriterionFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [minAmount, setMinAmount] = useState<string>('');
  const [maxAmount, setMaxAmount] = useState<string>('');
  const [dateFilter, setDateFilter] = useState<string>('all');
  const [showFilters, setShowFilters] = useState(false);

  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  // Sorting state
  const [sortBy, setSortBy] = useState<SortField>('created_at');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');

  // Evaluation presets for filter dropdown
  const [presetOptions, setPresetOptions] = useState<EvaluationPresetOption[]>([]);

  useEffect(() => {
    async function loadPresets() {
      try {
        const res = await fetch('/api/pledges/evaluation-presets');
        if (res.ok) {
          const data = await res.json();
          setPresetOptions((data.presets || []).map((p: { id: string; label: string }) => ({ id: p.id, label: p.label })));
        }
      } catch { /* filter dropdown will just be empty */ }
    }
    loadPresets();
  }, []);

  // Fetch pledges with filters
  const fetchPledges = async () => {
    // Don't fetch if auth is still loading
    if (authLoading) {
      return;
    }

    // Don't fetch if not authenticated
    if (!isAuthenticated) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);

      // Build query parameters
      const params = new URLSearchParams({
        page: currentPage.toString(),
        limit: pageSize.toString(),
        sortBy: sortBy,
        sortOrder: sortOrder,
      });

      if (statusFilter !== 'all') {
        params.append('status', statusFilter);
      }

      const response = await fetch(`/api/pledges?${params.toString()}`);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ error: 'Request failed' }));
        throw new Error(errorData.error || `Request failed with status ${response.status}`);
      }

      const result = await response.json();
      setPledgesData(result);
    } catch (err: unknown) {
      console.error('[PledgesPage] Fetch error:', err);
      setError(err instanceof Error ? err.message : 'Failed to load pledges');
    } finally {
      setLoading(false);
    }
  };

  // Effect to fetch pledges when filters change
  useEffect(() => {
    fetchPledges();
  }, [currentPage, pageSize, statusFilter, sortBy, sortOrder, isAuthenticated, authLoading]);

  // Filter pledges client-side for search and amount filters
  const filteredPledges = pledgesData?.pledges.filter(pledge => {
    // Search filter
    if (searchQuery) {
      const searchLower = searchQuery.toLowerCase();
      if (!pledge.task_description?.toLowerCase().includes(searchLower) &&
          !pledge.taskDescription?.toLowerCase().includes(searchLower) &&
          !pledge.evaluation_criterion?.toLowerCase().includes(searchLower) &&
          !pledge.evaluationCriterion?.toLowerCase().includes(searchLower)) {
        return false;
      }
    }

    // Criterion filter
    if (criterionFilter !== 'all') {
      const criterion = pledge.evaluation_criterion || pledge.evaluationCriterion;
      if (criterion !== criterionFilter) {
        return false;
      }
    }

    // Amount filter
    if (minAmount && parseFloat(pledge.amount) < parseFloat(minAmount)) {
      return false;
    }
    if (maxAmount && parseFloat(pledge.amount) > parseFloat(maxAmount)) {
      return false;
    }

    // Date filter
    if (dateFilter !== 'all') {
      const now = new Date();
      const deadline = new Date(pledge.deadline);
      const diffDays = Math.ceil((deadline.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));

      if (dateFilter === 'today' && diffDays !== 0) return false;
      if (dateFilter === 'week' && (diffDays < 0 || diffDays > 7)) return false;
      if (dateFilter === 'month' && (diffDays < 0 || diffDays > 30)) return false;
      if (dateFilter === 'past' && diffDays >= 0) return false;
    }

    return true;
  }) || [];

  // Handle sorting
  const handleSort = (field: SortField) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(field);
      setSortOrder('desc');
    }
    setCurrentPage(1); // Reset to first page when sorting changes
  };

  // Clear all filters
  const clearFilters = () => {
    setSearchQuery('');
    setCriterionFilter('all');
    setStatusFilter('all');
    setMinAmount('');
    setMaxAmount('');
    setDateFilter('all');
    setCurrentPage(1);
  };

  // Get status badge styling
  const getStatusBadge = (status: string) => {
    const styles = {
      active: 'bg-whoop-teal/10 text-whoop-teal border-whoop-teal/30',
      completed: 'bg-green-500/10 text-green-500 border-green-500/30',
      failed: 'bg-red-500/10 text-red-500 border-red-500/30',
      expired: 'bg-gray-500/10 text-gray-400 border-gray-500/30',
      cancelled: 'bg-gray-500/10 text-gray-400 border-gray-500/30'
    };

    return styles[status as keyof typeof styles] || styles.active;
  };

  // Loading state
  if (loading && !pledgesData) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">PLEDGES</h1>
          <p className="text-gray-400 mt-2">Loading pledges...</p>
        </div>
        <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
          <div className="px-6 py-8">
            <div className="animate-pulse space-y-4">
              {[1, 2, 3, 4, 5].map((i) => (
                <div key={i} className="h-16 bg-gray-800/50 rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">PLEDGES</h1>
          <p className="text-red-500 mt-2">Error: {error}</p>
        </div>
        <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg">
          <div className="px-6 py-8 text-center">
            <button
              onClick={() => fetchPledges()}
              className="px-6 py-3 bg-black border-2 border-whoop-white text-whoop-white font-bold uppercase tracking-wider rounded-md hover:bg-gray-800 transition-colors"
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  const totalPages = pledgesData?.pagination.pages || 1;
  const hasActiveFilters = searchQuery || criterionFilter !== 'all' || statusFilter !== 'all' || minAmount || maxAmount || dateFilter !== 'all';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold uppercase tracking-wider text-white">PLEDGES</h1>
          <p className="text-gray-400 mt-1">
            {pledgesData?.pagination.total || 0} total pledges
            {filteredPledges.length !== pledgesData?.pledges.length &&
              ` • ${filteredPledges.length} shown`}
          </p>
        </div>
        <button
          onClick={() => setShowFilters(!showFilters)}
          className={`flex items-center gap-2 px-4 py-2 rounded-md border transition-colors ${
            showFilters || hasActiveFilters
              ? 'bg-gray-800 text-white border-gray-700'
              : 'bg-whoop-black text-white border-gray-800 hover:bg-gray-800'
          }`}
        >
          <FunnelIcon className="h-5 w-5" />
          <span className="font-semibold">Filters</span>
          {hasActiveFilters && (
            <span className="bg-whoop-teal text-black text-xs font-bold rounded-full w-5 h-5 flex items-center justify-center">
              !
            </span>
          )}
        </button>
      </div>

      {/* Filters Panel */}
      {showFilters && (
        <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Evaluation Criterion Filter */}
            <div>
              <label className="block text-sm font-semibold text-gray-400 uppercase mb-2">
                Evaluation Criterion
              </label>
              <select
                value={criterionFilter}
                onChange={(e) => setCriterionFilter(e.target.value)}
                className="w-full px-3 py-2 bg-black border border-gray-800 rounded-md text-white focus:outline-none focus:border-gray-600"
              >
                <option value="all">All Criteria</option>
                {presetOptions.map((p) => (
                  <option key={p.id} value={p.id}>{p.label}</option>
                ))}
              </select>
            </div>

            {/* Status Filter */}
            <div>
              <label className="block text-sm font-semibold text-gray-400 uppercase mb-2">
                Status
              </label>
              <select
                value={statusFilter}
                onChange={(e) => { setStatusFilter(e.target.value); setCurrentPage(1); }}
                className="w-full px-3 py-2 bg-black border border-gray-800 rounded-md text-white focus:outline-none focus:border-gray-600"
              >
                <option value="all">All Statuses</option>
                <option value="active">Active</option>
                <option value="completed">Completed</option>
                <option value="failed">Failed</option>
                <option value="expired">Expired</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>

            {/* Amount Range */}
            <div>
              <label className="block text-sm font-semibold text-gray-400 uppercase mb-2">
                Amount Range
              </label>
              <div className="flex gap-2">
                <input
                  type="number"
                  value={minAmount}
                  onChange={(e) => setMinAmount(e.target.value)}
                  placeholder="Min"
                  className="w-1/2 px-3 py-2 bg-black border border-gray-800 rounded-md text-white placeholder-gray-500 focus:outline-none focus:border-gray-600"
                />
                <input
                  type="number"
                  value={maxAmount}
                  onChange={(e) => setMaxAmount(e.target.value)}
                  placeholder="Max"
                  className="w-1/2 px-3 py-2 bg-black border border-gray-800 rounded-md text-white placeholder-gray-500 focus:outline-none focus:border-gray-600"
                />
              </div>
            </div>

            {/* Date Filter */}
            <div>
              <label className="block text-sm font-semibold text-gray-400 uppercase mb-2">
                Deadline
              </label>
              <select
                value={dateFilter}
                onChange={(e) => setDateFilter(e.target.value)}
                className="w-full px-3 py-2 bg-black border border-gray-800 rounded-md text-white focus:outline-none focus:border-gray-600"
              >
                <option value="all">All Dates</option>
                <option value="today">Today</option>
                <option value="week">Next 7 Days</option>
                <option value="month">Next 30 Days</option>
                <option value="past">Past Due</option>
              </select>
            </div>
          </div>

          {/* Clear Filters */}
          {hasActiveFilters && (
            <div className="mt-4 flex justify-end">
              <button
                onClick={clearFilters}
                className="flex items-center gap-2 px-4 py-2 text-gray-400 hover:text-white transition-colors"
              >
                <XMarkIcon className="h-5 w-5" />
                <span className="font-semibold">Clear All Filters</span>
              </button>
            </div>
          )}
        </div>
      )}

      {/* Pledges Table */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg overflow-hidden">
        {filteredPledges.length === 0 ? (
          <div className="text-center py-16 px-6">
            <div className="mx-auto h-16 w-16 text-gray-600 mb-4">
              <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <h3 className="text-lg font-bold uppercase text-white mb-2">
              {hasActiveFilters ? 'No Matching Pledges' : 'No Pledges Yet'}
            </h3>
            <p className="text-gray-400 mb-6">
              {hasActiveFilters
                ? 'Try adjusting your filters to see more results.'
                : 'Get started by creating your first pledge.'}
            </p>
            {!hasActiveFilters && (
              isAuthenticated ? (
                <Link
                  href="/pledges/create"
                  className="inline-flex items-center gap-2 px-6 py-3 bg-black border-2 border-whoop-teal text-whoop-teal font-bold uppercase tracking-wider rounded-md transition-colors"
                >
                  Pledge
                </Link>
              ) : (
                <div className="text-center">
                  <div className="inline-flex items-center gap-2 px-6 py-3 bg-black border-2 border-gray-700 text-gray-500 font-bold uppercase tracking-wider rounded-md cursor-not-allowed">
                    Pledge
                  </div>
                  <p className="text-gray-400 text-sm mt-2">Please login to create a pledge</p>
                </div>
              )
            )}
          </div>
        ) : (
          <>
            {/* Desktop Table */}
            <div className="hidden md:block overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-800">
                <thead className="bg-black/50">
                  <tr>
                    <th
                      className="px-6 py-4 text-left text-xs font-bold text-gray-400 uppercase tracking-wider cursor-pointer hover:text-white transition-colors"
                      onClick={() => handleSort('created_at')}
                    >
                      <div className="flex items-center gap-2">
                        Task
                        {sortBy === 'created_at' && (
                          sortOrder === 'asc' ? <ArrowUpIcon className="h-4 w-4" /> : <ArrowDownIcon className="h-4 w-4" />
                        )}
                      </div>
                    </th>
                    <th
                      className="px-6 py-4 text-left text-xs font-bold text-gray-400 uppercase tracking-wider cursor-pointer hover:text-white transition-colors"
                      onClick={() => handleSort('amount')}
                    >
                      <div className="flex items-center gap-2">
                        Amount
                        {sortBy === 'amount' && (
                          sortOrder === 'asc' ? <ArrowUpIcon className="h-4 w-4" /> : <ArrowDownIcon className="h-4 w-4" />
                        )}
                      </div>
                    </th>
                    <th
                      className="px-6 py-4 text-left text-xs font-bold text-gray-400 uppercase tracking-wider cursor-pointer hover:text-white transition-colors"
                      onClick={() => handleSort('deadline')}
                    >
                      <div className="flex items-center gap-2">
                        Deadline
                        {sortBy === 'deadline' && (
                          sortOrder === 'asc' ? <ArrowUpIcon className="h-4 w-4" /> : <ArrowDownIcon className="h-4 w-4" />
                        )}
                      </div>
                    </th>
                    <th
                      className="px-6 py-4 text-left text-xs font-bold text-gray-400 uppercase tracking-wider cursor-pointer hover:text-white transition-colors"
                      onClick={() => handleSort('status')}
                    >
                      <div className="flex items-center gap-2">
                        Status
                        {sortBy === 'status' && (
                          sortOrder === 'asc' ? <ArrowUpIcon className="h-4 w-4" /> : <ArrowDownIcon className="h-4 w-4" />
                        )}
                      </div>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-800">
                  {filteredPledges.map((pledge) => (
                    <tr key={pledge.id} className="hover:bg-gray-900/30 transition-colors">
                      <td className="px-6 py-4">
                        <div className="text-sm font-semibold text-white">
                          {pledge.task_description || pledge.taskDescription}
                        </div>
                        <div className="text-xs text-gray-500 uppercase tracking-wide mt-1">
                          {pledge.evaluation_criterion?.replace(/_/g, ' ') || pledge.evaluationCriterion?.replace(/_/g, ' ')}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm font-bold text-white">
                          ${parseFloat(pledge.amount).toFixed(2)}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm text-gray-300">
                          {new Date(pledge.deadline).toLocaleDateString('en-US', {
                            month: 'short',
                            day: 'numeric',
                            year: 'numeric'
                          })}
                        </div>
                        <div className="text-xs text-gray-500">
                          {new Date(pledge.deadline).toLocaleTimeString('en-US', {
                            hour: 'numeric',
                            minute: '2-digit'
                          })}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`inline-flex items-center px-3 py-1 text-xs font-bold uppercase rounded-full border ${getStatusBadge(pledge.status)}`}>
                          {pledge.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Mobile Cards */}
            <div className="md:hidden divide-y divide-gray-800">
              {filteredPledges.map((pledge) => (
                <div key={pledge.id} className="p-4 hover:bg-gray-900/30 transition-colors">
                  <div className="flex justify-between items-start mb-2">
                    <div className="flex-1">
                      <div className="text-sm font-semibold text-white mb-1">
                        {pledge.task_description || pledge.taskDescription || pledge.task}
                      </div>
                      <div className="text-xs text-gray-500 uppercase tracking-wide">
                        {pledge.evaluation_criterion?.replace(/_/g, ' ') || pledge.evaluationCriterion?.replace(/_/g, ' ')}
                      </div>
                    </div>
                    <span className={`inline-flex items-center px-2 py-1 text-xs font-bold uppercase rounded-full border ${getStatusBadge(pledge.status)}`}>
                      {pledge.status}
                    </span>
                  </div>
                  <div className="flex justify-between items-center mt-3">
                    <div>
                      <div className="text-sm font-bold text-white">
                        ${parseFloat(pledge.amount).toFixed(2)}
                      </div>
                      <div className="text-xs text-gray-500">
                        Due {new Date(pledge.deadline).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                      </div>
                    </div>
                    <Link
                      href={`/pledges/${pledge.id}`}
                      className="text-sm font-semibold text-whoop-teal hover:text-whoop-teal/80 transition-colors"
                    >
                      View
                    </Link>
                  </div>
                </div>
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="bg-black/50 px-6 py-4 border-t border-gray-800">
                <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
                  <div className="text-sm text-gray-400">
                    Page {currentPage} of {totalPages}
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                      className="p-2 rounded-md border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:text-gray-400 disabled:hover:border-gray-800 transition-colors"
                    >
                      <ChevronLeftIcon className="h-5 w-5" />
                    </button>
                    <div className="flex gap-1">
                      {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                        let pageNum;
                        if (totalPages <= 5) {
                          pageNum = i + 1;
                        } else if (currentPage <= 3) {
                          pageNum = i + 1;
                        } else if (currentPage >= totalPages - 2) {
                          pageNum = totalPages - 4 + i;
                        } else {
                          pageNum = currentPage - 2 + i;
                        }

                        return (
                          <button
                            key={pageNum}
                            onClick={() => setCurrentPage(pageNum)}
                            className={`w-10 h-10 rounded-md font-semibold transition-colors ${
                              currentPage === pageNum
                                ? 'bg-whoop-teal text-black'
                                : 'border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal'
                            }`}
                          >
                            {pageNum}
                          </button>
                        );
                      })}
                    </div>
                    <button
                      onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                      disabled={currentPage === totalPages}
                      className="p-2 rounded-md border border-gray-800 text-gray-400 hover:text-whoop-teal hover:border-whoop-teal disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:text-gray-400 disabled:hover:border-gray-800 transition-colors"
                    >
                      <ChevronRightIcon className="h-5 w-5" />
                    </button>
                  </div>
                  <select
                    value={pageSize}
                    onChange={(e) => { setPageSize(Number(e.target.value)); setCurrentPage(1); }}
                    className="px-3 py-2 bg-black border border-gray-800 rounded-md text-white text-sm focus:outline-none focus:border-whoop-teal"
                  >
                    <option value={10}>10 per page</option>
                    <option value={20}>20 per page</option>
                    <option value={50}>50 per page</option>
                    <option value={100}>100 per page</option>
                  </select>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
