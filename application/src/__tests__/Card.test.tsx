import { render, screen } from '@testing-library/react';
import Card, { CardHeader, CardContent } from '@/components/ui/Card';

describe('Card', () => {
  it('renders children', () => {
    render(<Card>Card content</Card>);
    expect(screen.getByText('Card content')).toBeInTheDocument();
  });

  it('applies custom className', () => {
    render(<Card className="mt-4">Content</Card>);
    const card = screen.getByText('Content').closest('div');
    expect(card?.className).toContain('mt-4');
  });

  it('has default styling classes', () => {
    render(<Card>Content</Card>);
    const card = screen.getByText('Content').closest('div');
    expect(card?.className).toContain('shadow');
    expect(card?.className).toContain('rounded-lg');
  });
});

describe('CardHeader', () => {
  it('renders children', () => {
    render(<CardHeader>Header Text</CardHeader>);
    expect(screen.getByText('Header Text')).toBeInTheDocument();
  });

  it('applies custom className', () => {
    render(<CardHeader className="border-b">Title</CardHeader>);
    const header = screen.getByText('Title').closest('div');
    expect(header?.className).toContain('border-b');
  });
});

describe('CardContent', () => {
  it('renders children', () => {
    render(<CardContent>Body content</CardContent>);
    expect(screen.getByText('Body content')).toBeInTheDocument();
  });

  it('applies custom className', () => {
    render(<CardContent className="text-center">Body</CardContent>);
    const content = screen.getByText('Body').closest('div');
    expect(content?.className).toContain('text-center');
  });
});

describe('Card composition', () => {
  it('renders Card with Header and Content together', () => {
    render(
      <Card>
        <CardHeader>My Title</CardHeader>
        <CardContent>My Body</CardContent>
      </Card>
    );
    expect(screen.getByText('My Title')).toBeInTheDocument();
    expect(screen.getByText('My Body')).toBeInTheDocument();
  });
});
