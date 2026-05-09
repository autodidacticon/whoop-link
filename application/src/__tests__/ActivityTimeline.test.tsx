import { render, screen } from '@testing-library/react';
import ActivityTimeline from '@/components/dashboard/ActivityTimeline';

const now = new Date();
const fiveMinAgo = new Date(now.getTime() - 5 * 60000).toISOString();
const oneHourAgo = new Date(now.getTime() - 60 * 60000).toISOString();
const twoDaysAgo = new Date(now.getTime() - 2 * 86400000).toISOString();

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
    created_at: oneHourAgo,
    updated_at: oneHourAgo,
    ...overrides,
  };
}

describe('ActivityTimeline', () => {
  it('shows empty state when no pledges', () => {
    render(<ActivityTimeline pledges={[]} />);
    expect(screen.getByText('No recent activity')).toBeInTheDocument();
  });

  it('renders creation activity for an active pledge', () => {
    const pledges = [makePledge()];
    render(<ActivityTimeline pledges={pledges} />);
    expect(screen.getByText('Pledge Created')).toBeInTheDocument();
    expect(screen.getByText('Run 5 miles')).toBeInTheDocument();
    expect(screen.getByText('Pledged $50.00')).toBeInTheDocument();
  });

  it('renders both creation and completion activities for completed pledge', () => {
    const pledges = [makePledge({
      status: 'completed',
      created_at: twoDaysAgo,
      updated_at: fiveMinAgo,
    })];
    render(<ActivityTimeline pledges={pledges} />);
    expect(screen.getByText('Pledge Created')).toBeInTheDocument();
    expect(screen.getByText('Pledge Completed')).toBeInTheDocument();
    expect(screen.getByText(/Successfully completed/)).toBeInTheDocument();
  });

  it('renders failure activity for failed pledge', () => {
    const pledges = [makePledge({
      status: 'failed',
      created_at: twoDaysAgo,
      updated_at: oneHourAgo,
    })];
    render(<ActivityTimeline pledges={pledges} />);
    expect(screen.getByText('Pledge Failed')).toBeInTheDocument();
    expect(screen.getByText(/forfeited/)).toBeInTheDocument();
  });

  it('sorts activities by most recent first', () => {
    const pledges = [
      makePledge({ id: 1, task_description: 'Older pledge', created_at: twoDaysAgo, updated_at: twoDaysAgo }),
      makePledge({ id: 2, task_description: 'Newer pledge', created_at: fiveMinAgo, updated_at: fiveMinAgo }),
    ];
    render(<ActivityTimeline pledges={pledges} />);

    const titles = screen.getAllByText(/pledge/i).filter(el => el.className.includes('font-semibold'));
    // The newer pledge should appear first
    expect(titles[0].textContent).toBe('Newer pledge');
  });

  it('limits items to maxItems', () => {
    const pledges = Array.from({ length: 10 }, (_, i) =>
      makePledge({
        id: i + 1,
        task_description: `Pledge ${i + 1}`,
        created_at: new Date(now.getTime() - i * 3600000).toISOString(),
        updated_at: new Date(now.getTime() - i * 3600000).toISOString(),
      })
    );
    render(<ActivityTimeline pledges={pledges} maxItems={3} />);

    const labels = screen.getAllByText('Pledge Created');
    expect(labels.length).toBe(3);
  });

  it('shows relative time for recent activities', () => {
    const pledges = [makePledge({ created_at: fiveMinAgo, updated_at: fiveMinAgo })];
    render(<ActivityTimeline pledges={pledges} />);
    expect(screen.getByText('5m ago')).toBeInTheDocument();
  });
});
