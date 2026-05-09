'use client';

import {
  PlusCircleIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon,
  ArrowPathIcon,
} from '@heroicons/react/24/outline';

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

interface ActivityItem {
  id: string;
  type: 'created' | 'completed' | 'failed' | 'active' | 'cancelled';
  title: string;
  description: string;
  amount: string;
  timestamp: string;
}

function getActivityIcon(type: ActivityItem['type']) {
  switch (type) {
    case 'created':
      return <PlusCircleIcon className="h-5 w-5 text-whoop-strain" />;
    case 'completed':
      return <CheckCircleIcon className="h-5 w-5 text-whoop-recovery-high" />;
    case 'failed':
      return <XCircleIcon className="h-5 w-5 text-whoop-recovery-low" />;
    case 'cancelled':
      return <XCircleIcon className="h-5 w-5 text-gray-500" />;
    case 'active':
      return <ClockIcon className="h-5 w-5 text-whoop-teal" />;
    default:
      return <ArrowPathIcon className="h-5 w-5 text-gray-400" />;
  }
}

function getActivityLabel(type: ActivityItem['type']): string {
  switch (type) {
    case 'created':
      return 'Pledge Created';
    case 'completed':
      return 'Pledge Completed';
    case 'failed':
      return 'Pledge Failed';
    case 'cancelled':
      return 'Pledge Cancelled';
    case 'active':
      return 'Pledge Active';
    default:
      return 'Activity';
  }
}

function getActivityColor(type: ActivityItem['type']): string {
  switch (type) {
    case 'created':
      return 'border-whoop-strain/30';
    case 'completed':
      return 'border-whoop-recovery-high/30';
    case 'failed':
      return 'border-whoop-recovery-low/30';
    case 'cancelled':
      return 'border-gray-700';
    case 'active':
      return 'border-whoop-teal/30';
    default:
      return 'border-gray-800';
  }
}

function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
}

/**
 * Derive activity items from pledge data.
 * Each pledge generates at least one activity event (creation).
 * If the pledge has been updated (status changed), we generate a second event.
 */
function deriveActivities(pledges: Pledge[]): ActivityItem[] {
  const activities: ActivityItem[] = [];

  for (const pledge of pledges) {
    const taskName = pledge.task_description || pledge.taskDescription || pledge.task || 'Unnamed pledge';

    // Creation event
    activities.push({
      id: `${pledge.id}-created`,
      type: 'created',
      title: taskName,
      description: `Pledged $${parseFloat(pledge.amount).toFixed(2)}`,
      amount: pledge.amount,
      timestamp: pledge.created_at,
    });

    // Status change event (if status is not active, it means it was evaluated)
    if (pledge.status !== 'active' && pledge.updated_at !== pledge.created_at) {
      activities.push({
        id: `${pledge.id}-${pledge.status}`,
        type: pledge.status as ActivityItem['type'],
        title: taskName,
        description: pledge.status === 'completed'
          ? `Successfully completed! $${parseFloat(pledge.amount).toFixed(2)} saved`
          : pledge.status === 'failed'
            ? `Failed - $${parseFloat(pledge.amount).toFixed(2)} forfeited`
            : `Status changed to ${pledge.status}`,
        amount: pledge.amount,
        timestamp: pledge.updated_at,
      });
    }
  }

  // Sort by timestamp descending (most recent first)
  activities.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());

  return activities;
}

interface ActivityTimelineProps {
  pledges: Pledge[];
  maxItems?: number;
}

export default function ActivityTimeline({ pledges, maxItems = 8 }: ActivityTimelineProps) {
  const activities = deriveActivities(pledges).slice(0, maxItems);

  if (activities.length === 0) {
    return (
      <div className="text-center py-8">
        <ClockIcon className="h-8 w-8 text-gray-600 mx-auto mb-3" />
        <p className="text-gray-500 text-sm">No recent activity</p>
      </div>
    );
  }

  return (
    <div className="flow-root">
      <ul className="-mb-4">
        {activities.map((activity, idx) => (
          <li key={activity.id} className="relative pb-4">
            {/* Connector line */}
            {idx < activities.length - 1 && (
              <span
                className="absolute left-[18px] top-10 -ml-px h-full w-0.5 bg-gray-800"
                aria-hidden="true"
              />
            )}

            <div className={`relative flex items-start space-x-3 p-3 rounded-lg border ${getActivityColor(activity.type)} bg-black/30`}>
              {/* Icon */}
              <div className="flex-shrink-0 pt-0.5">
                {getActivityIcon(activity.type)}
              </div>

              {/* Content */}
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-bold uppercase tracking-wider text-gray-400">
                    {getActivityLabel(activity.type)}
                  </p>
                  <time className="text-xs text-gray-500" dateTime={activity.timestamp}>
                    {formatRelativeTime(activity.timestamp)}
                  </time>
                </div>
                <p className="mt-1 text-sm font-semibold text-white truncate">
                  {activity.title}
                </p>
                <p className="mt-0.5 text-xs text-gray-400">
                  {activity.description}
                </p>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
