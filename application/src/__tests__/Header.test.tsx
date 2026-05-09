import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Header from '@/components/layout/Header';

// Mock the AuthContext
const mockLogin = jest.fn();
const mockLogout = jest.fn();

jest.mock('@/contexts/AuthContext', () => ({
  useAuth: jest.fn(),
}));

// Import the mocked module
import { useAuth } from '@/contexts/AuthContext';
const mockedUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;

function setAuthState(overrides: Partial<ReturnType<typeof useAuth>> = {}) {
  mockedUseAuth.mockReturnValue({
    user: null,
    isAuthenticated: false,
    isLoading: false,
    login: mockLogin,
    logout: mockLogout,
    refreshSession: jest.fn(),
    ...overrides,
  });
}

describe('Header', () => {
  const onMenuToggle = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('when not authenticated', () => {
    beforeEach(() => {
      setAuthState({ isAuthenticated: false, user: null });
    });

    it('renders a sign-in button', () => {
      render(<Header onMenuToggle={onMenuToggle} />);
      expect(screen.getByTitle('Sign in with Whoop')).toBeInTheDocument();
    });

    it('calls login when sign-in button is clicked', async () => {
      render(<Header onMenuToggle={onMenuToggle} />);
      await userEvent.click(screen.getByTitle('Sign in with Whoop'));
      expect(mockLogin).toHaveBeenCalledTimes(1);
    });
  });

  describe('when authenticated', () => {
    beforeEach(() => {
      setAuthState({
        isAuthenticated: true,
        user: { id: '1', email: 'test@example.com', name: 'Test User' },
      });
    });

    it('renders user initial instead of sign-in button', () => {
      render(<Header onMenuToggle={onMenuToggle} />);
      expect(screen.getByText('T')).toBeInTheDocument();
      expect(screen.queryByTitle('Sign in with Whoop')).not.toBeInTheDocument();
    });

    it('shows sign out option in dropdown', () => {
      render(<Header onMenuToggle={onMenuToggle} />);
      expect(screen.getByText('Sign out')).toBeInTheDocument();
    });

    it('shows settings link in dropdown', () => {
      render(<Header onMenuToggle={onMenuToggle} />);
      expect(screen.getByText('Settings')).toBeInTheDocument();
    });

    it('calls logout when sign out is clicked', async () => {
      render(<Header onMenuToggle={onMenuToggle} />);
      await userEvent.click(screen.getByText('Sign out'));
      expect(mockLogout).toHaveBeenCalledTimes(1);
    });

    it('displays first letter of email when name is not set', () => {
      setAuthState({
        isAuthenticated: true,
        user: { id: '1', email: 'alice@example.com' },
      });
      render(<Header onMenuToggle={onMenuToggle} />);
      expect(screen.getByText('a')).toBeInTheDocument();
    });
  });
});
