import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Sidebar from '@/components/layout/Sidebar';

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
    // eslint-disable-next-line @next/next/no-img-element
    return <img alt={alt} {...props} />;
  };
});

// Mock AuthContext
jest.mock('@/contexts/AuthContext', () => ({
  useAuth: jest.fn(),
}));

import { useAuth } from '@/contexts/AuthContext';
import { usePathname } from 'next/navigation';

const mockedUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;
const mockedUsePathname = usePathname as jest.MockedFunction<typeof usePathname>;

function setAuthState(isAuthenticated: boolean) {
  mockedUseAuth.mockReturnValue({
    user: isAuthenticated ? { id: '1', email: 'test@example.com' } : null,
    isAuthenticated,
    isLoading: false,
    login: jest.fn(),
    logout: jest.fn(),
    refreshSession: jest.fn(),
  });
}

describe('Sidebar', () => {
  const onToggle = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    mockedUsePathname.mockReturnValue('/');
  });

  describe('when authenticated', () => {
    beforeEach(() => {
      setAuthState(true);
    });

    it('renders all navigation items including auth-required ones', () => {
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      expect(screen.getByText('Dashboard')).toBeInTheDocument();
      expect(screen.getByText('Create Pledge')).toBeInTheDocument();
      expect(screen.getByText('Public Pledges')).toBeInTheDocument();
      expect(screen.getByText('Users')).toBeInTheDocument();
      expect(screen.getByText('Analytics')).toBeInTheDocument();
    });

    it('renders WHOOP branding', () => {
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      expect(screen.getByAltText('WHOOP')).toBeInTheDocument();
      expect(screen.getByText('Pledge')).toBeInTheDocument();
    });

    it('highlights the active navigation item', () => {
      mockedUsePathname.mockReturnValue('/pledges/create');
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      const createLink = screen.getByText('Create Pledge').closest('a');
      expect(createLink?.className).toContain('border-whoop-white');
    });
  });

  describe('when not authenticated', () => {
    beforeEach(() => {
      setAuthState(false);
    });

    it('hides auth-required navigation items', () => {
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      expect(screen.queryByText('Dashboard')).not.toBeInTheDocument();
      expect(screen.queryByText('Create Pledge')).not.toBeInTheDocument();
    });

    it('shows public navigation items', () => {
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      expect(screen.getByText('Public Pledges')).toBeInTheDocument();
      expect(screen.getByText('Users')).toBeInTheDocument();
      expect(screen.getByText('Analytics')).toBeInTheDocument();
    });
  });

  describe('mobile behavior', () => {
    it('renders close button', () => {
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      // XMarkIcon renders as an svg — find the button wrapping it
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThanOrEqual(1);
    });

    it('calls onToggle when close button is clicked', async () => {
      setAuthState(true);
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      const closeButton = screen.getAllByRole('button')[0];
      await userEvent.click(closeButton);
      expect(onToggle).toHaveBeenCalledTimes(1);
    });

    it('renders backdrop when open', () => {
      setAuthState(true);
      render(<Sidebar isOpen={true} onToggle={onToggle} />);
      // Backdrop is a div with onClick={onToggle}, bg-black, bg-opacity-50
      // It doesn't have a role, but we can verify it exists by class
      const sidebar = document.querySelector('.bg-opacity-50');
      expect(sidebar).toBeInTheDocument();
    });

    it('does not render backdrop when closed', () => {
      setAuthState(true);
      render(<Sidebar isOpen={false} onToggle={onToggle} />);
      const backdrop = document.querySelector('.bg-opacity-50');
      expect(backdrop).not.toBeInTheDocument();
    });
  });
});
