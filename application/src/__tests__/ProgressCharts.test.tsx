import { render, screen } from '@testing-library/react';
import ProgressCharts from '@/components/dashboard/ProgressCharts';

// Mock recharts to avoid SVG/ResizeObserver issues in jsdom
jest.mock('recharts', () => {
  const OriginalModule = jest.requireActual('recharts');
  return {
    ...OriginalModule,
    ResponsiveContainer: ({ children }: any) => (
      <div data-testid="responsive-container" style={{ width: 400, height: 300 }}>
        {children}
      </div>
    ),
  };
});

const now = new Date();

function makePledge(overrides: Record<string, any> = {}) {
  return {
    id: 1,
    user_id: 1,
    amount: '50.00',
    task_description: 'Run 5 miles',
    evaluation_criterion: 'workout_distance',
    target_value: 5,
    target_unit: 'miles',
    deadline: new Date(now.getTime() + 86400000).toISOString(),
    status: 'active',
    created_at: now.toISOString(),
    updated_at: now.toISOString(),
    ...overrides,
  };
}

describe('ProgressCharts', () => {
  it('shows empty state when no pledges', () => {
    render(<ProgressCharts pledges={[]} />);
    expect(screen.getByText('Create pledges to see your progress charts')).toBeInTheDocument();
  });

  it('renders chart sections when pledges exist', () => {
    const pledges = [
      makePledge({ id: 1, status: 'completed' }),
      makePledge({ id: 2, status: 'failed' }),
      makePledge({ id: 3, status: 'active' }),
    ];
    render(<ProgressCharts pledges={pledges} />);
    expect(screen.getByText('Pledge Status')).toBeInTheDocument();
    expect(screen.getByText('Monthly Trends')).toBeInTheDocument();
  });

  it('displays correct success rate', () => {
    const pledges = [
      makePledge({ id: 1, status: 'completed' }),
      makePledge({ id: 2, status: 'completed' }),
      makePledge({ id: 3, status: 'failed' }),
      makePledge({ id: 4, status: 'active' }),
    ];
    render(<ProgressCharts pledges={pledges} />);
    // 2 completed out of 4 total = 50%
    expect(screen.getByText('50%')).toBeInTheDocument();
    expect(screen.getByText('Success')).toBeInTheDocument();
  });

  it('shows legend with status counts', () => {
    const pledges = [
      makePledge({ id: 1, status: 'completed' }),
      makePledge({ id: 2, status: 'completed' }),
      makePledge({ id: 3, status: 'failed' }),
    ];
    render(<ProgressCharts pledges={pledges} />);
    expect(screen.getByText('Completed (2)')).toBeInTheDocument();
    expect(screen.getByText('Failed (1)')).toBeInTheDocument();
  });

  it('renders responsive containers for charts', () => {
    const pledges = [makePledge()];
    render(<ProgressCharts pledges={pledges} />);
    const containers = screen.getAllByTestId('responsive-container');
    expect(containers.length).toBe(2); // pie + bar chart
  });
});
