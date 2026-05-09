'use client';

import {
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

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

const STATUS_COLORS: Record<string, string> = {
  completed: '#16EC06', // whoop-recovery-high
  active: '#00F19F',    // whoop-teal
  failed: '#FF0026',    // whoop-recovery-low
  cancelled: '#6B7280', // gray-500
};

const CHART_TEXT = '#9CA3AF'; // gray-400

interface ProgressChartsProps {
  pledges: Pledge[];
}

/**
 * Custom tooltip styled to match WHOOP dark theme.
 */
function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs shadow-lg">
      <p className="text-gray-400 font-semibold mb-1">{label}</p>
      {payload.map((entry: any, i: number) => (
        <p key={i} style={{ color: entry.color }} className="font-bold">
          {entry.name}: {entry.value}
        </p>
      ))}
    </div>
  );
}

/**
 * Derive monthly pledge counts for the bar chart.
 * Shows the last 6 months of pledge activity grouped by status.
 */
function getMonthlyData(pledges: Pledge[]) {
  const now = new Date();
  const months: { month: string; completed: number; failed: number; active: number }[] = [];

  for (let i = 5; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
    const monthKey = d.toLocaleDateString('en-US', { month: 'short' });
    const year = d.getFullYear();
    const month = d.getMonth();

    const monthPledges = pledges.filter(p => {
      const created = new Date(p.created_at);
      return created.getFullYear() === year && created.getMonth() === month;
    });

    months.push({
      month: monthKey,
      completed: monthPledges.filter(p => p.status === 'completed').length,
      failed: monthPledges.filter(p => p.status === 'failed').length,
      active: monthPledges.filter(p => p.status === 'active').length,
    });
  }

  return months;
}

/**
 * Derive status distribution data for the donut chart.
 */
function getStatusDistribution(pledges: Pledge[]) {
  const counts: Record<string, number> = {};
  for (const p of pledges) {
    counts[p.status] = (counts[p.status] || 0) + 1;
  }
  return Object.entries(counts)
    .map(([status, count]) => ({
      name: status.charAt(0).toUpperCase() + status.slice(1),
      value: count,
      color: STATUS_COLORS[status] || '#6B7280',
    }))
    .filter(d => d.value > 0);
}

export default function ProgressCharts({ pledges }: ProgressChartsProps) {
  const monthlyData = getMonthlyData(pledges);
  const statusData = getStatusDistribution(pledges);
  const totalPledges = pledges.length;
  const completedCount = pledges.filter(p => p.status === 'completed').length;
  const successRate = totalPledges > 0 ? Math.round((completedCount / totalPledges) * 100) : 0;

  if (totalPledges === 0) {
    return (
      <div className="text-center py-8">
        <p className="text-gray-500 text-sm">Create pledges to see your progress charts</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Pledge Status Distribution (Donut Chart) */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg p-5">
        <h4 className="text-sm font-bold uppercase tracking-wider text-gray-400 mb-4">
          Pledge Status
        </h4>
        <div className="flex items-center justify-center">
          <div className="relative" style={{ width: 200, height: 200 }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={statusData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={80}
                  paddingAngle={3}
                  dataKey="value"
                  stroke="none"
                >
                  {statusData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            {/* Center label */}
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
              <span className="text-2xl font-bold text-white">{successRate}%</span>
              <span className="text-xs text-gray-400 uppercase tracking-wider">Success</span>
            </div>
          </div>
        </div>
        {/* Legend */}
        <div className="flex flex-wrap justify-center gap-4 mt-4">
          {statusData.map((item) => (
            <div key={item.name} className="flex items-center gap-1.5">
              <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
              <span className="text-xs text-gray-400">{item.name} ({item.value})</span>
            </div>
          ))}
        </div>
      </div>

      {/* Monthly Pledge Trends (Stacked Bar Chart) */}
      <div className="bg-whoop-black border border-gray-800 rounded-lg shadow-lg p-5">
        <h4 className="text-sm font-bold uppercase tracking-wider text-gray-400 mb-4">
          Monthly Trends
        </h4>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={monthlyData} barGap={2}>
            <XAxis
              dataKey="month"
              tick={{ fill: CHART_TEXT, fontSize: 11 }}
              axisLine={{ stroke: '#374151' }}
              tickLine={false}
            />
            <YAxis
              tick={{ fill: CHART_TEXT, fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              allowDecimals={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="completed" name="Completed" fill={STATUS_COLORS.completed} radius={[2, 2, 0, 0]} stackId="stack" />
            <Bar dataKey="failed" name="Failed" fill={STATUS_COLORS.failed} radius={[2, 2, 0, 0]} stackId="stack" />
            <Bar dataKey="active" name="Active" fill={STATUS_COLORS.active} radius={[2, 2, 0, 0]} stackId="stack" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
