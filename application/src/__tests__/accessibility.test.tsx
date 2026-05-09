import { render } from '@testing-library/react';
import { axe, toHaveNoViolations } from 'jest-axe';
import Button from '@/components/ui/Button';
import Card, { CardHeader, CardContent } from '@/components/ui/Card';
import Header from '@/components/layout/Header';
import Sidebar from '@/components/layout/Sidebar';

expect.extend(toHaveNoViolations);

// Mock AuthContext
jest.mock('@/contexts/AuthContext', () => ({
  useAuth: jest.fn(),
}));

// Mock next/link
jest.mock('next/link', () => {
  return function MockLink({ children, href, ...props }: any) {
    return <a href={href} {...props}>{children}</a>;
  };
});

// Mock next/navigation
jest.mock('next/navigation', () => ({
  usePathname: jest.fn(() => '/'),
}));

// Mock next/image
jest.mock('next/image', () => {
  return function MockImage({ alt, ...props }: any) {
    return <img alt={alt} {...props} />;
  };
});

import { useAuth } from '@/contexts/AuthContext';
const mockedUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;

function setAuthState(overrides: Partial<ReturnType<typeof useAuth>> = {}) {
  mockedUseAuth.mockReturnValue({
    user: null,
    isAuthenticated: false,
    isLoading: false,
    login: jest.fn(),
    logout: jest.fn(),
    refreshSession: jest.fn(),
    ...overrides,
  });
}

describe('Accessibility (jest-axe)', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Button', () => {
    it('has no a11y violations with default props', async () => {
      const { container } = render(<Button>Click me</Button>);
      expect(await axe(container)).toHaveNoViolations();
    });

    it('has no a11y violations when disabled', async () => {
      const { container } = render(<Button disabled>Disabled</Button>);
      expect(await axe(container)).toHaveNoViolations();
    });

    it('has no a11y violations with all variants', async () => {
      const { container } = render(
        <div>
          <Button variant="primary">Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="outline">Outline</Button>
        </div>
      );
      expect(await axe(container)).toHaveNoViolations();
    });
  });

  describe('Card', () => {
    it('has no a11y violations', async () => {
      const { container } = render(
        <Card>
          <CardHeader>Title</CardHeader>
          <CardContent>Body content here</CardContent>
        </Card>
      );
      expect(await axe(container)).toHaveNoViolations();
    });
  });

  describe('Header', () => {
    it('has no a11y violations when not authenticated', async () => {
      setAuthState({ isAuthenticated: false, user: null });
      const { container } = render(<Header onMenuToggle={jest.fn()} />);
      expect(await axe(container)).toHaveNoViolations();
    });

    it('has no a11y violations when authenticated', async () => {
      setAuthState({
        isAuthenticated: true,
        user: { id: '1', email: 'test@example.com', name: 'Test User' },
      });
      const { container } = render(<Header onMenuToggle={jest.fn()} />);
      expect(await axe(container)).toHaveNoViolations();
    });
  });

  describe('Sidebar', () => {
    it('has no a11y violations when open and authenticated', async () => {
      setAuthState({
        isAuthenticated: true,
        user: { id: '1', email: 'test@example.com' },
      });
      const { container } = render(<Sidebar isOpen={true} onToggle={jest.fn()} />);
      expect(await axe(container)).toHaveNoViolations();
    });

    it('has no a11y violations when open and not authenticated', async () => {
      setAuthState({ isAuthenticated: false, user: null });
      const { container } = render(<Sidebar isOpen={true} onToggle={jest.fn()} />);
      expect(await axe(container)).toHaveNoViolations();
    });

    it('has no a11y violations when closed', async () => {
      setAuthState({ isAuthenticated: true, user: { id: '1', email: 'test@example.com' } });
      const { container } = render(<Sidebar isOpen={false} onToggle={jest.fn()} />);
      expect(await axe(container)).toHaveNoViolations();
    });
  });
});
