"""
Unit tests for the token refresh service.

Uses mocks for database queries and API calls to test the token refresh logic
without requiring actual database or WHOOP API connections.
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from db.models import User
from token_refresh_service import TokenRefreshService, get_token_refresh_service


class TestTokenRefreshService:
    """Test suite for TokenRefreshService."""

    @pytest.fixture
    def service(self):
        """Create a TokenRefreshService instance."""
        return TokenRefreshService(refresh_before_hours=24)

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        db = Mock()
        db.exec = Mock()
        db.add = Mock()
        db.commit = Mock()
        db.close = Mock()
        return db

    @pytest.fixture
    def mock_user_expiring(self):
        """Create a mock user with expiring token."""
        user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            whoop_user_id="whoop123",
            whoop_access_token="old_access_token",
            whoop_refresh_token="refresh_token_123",
            whoop_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            whoop_connected=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        return user

    @pytest.fixture
    def mock_user_no_refresh_token(self):
        """Create a mock user without refresh token."""
        user = User(
            id=2,
            username="testuser2",
            email="test2@example.com",
            whoop_user_id="whoop456",
            whoop_access_token="old_access_token",
            whoop_refresh_token=None,
            whoop_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            whoop_connected=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        return user

    @pytest.mark.asyncio
    async def test_refresh_expiring_tokens_no_users(self, service, mock_db):
        """Test refresh_expiring_tokens when no users have expiring tokens."""
        # Mock empty result from database
        mock_result = Mock()
        mock_result.all.return_value = []
        mock_db.exec.return_value = mock_result

        # Execute
        stats = await service.refresh_expiring_tokens(mock_db)

        # Verify
        assert stats["total_checked"] == 0
        assert stats["tokens_refreshed"] == 0
        assert stats["tokens_failed"] == 0
        assert stats["tokens_expired"] == 0
        mock_db.exec.assert_called_once()
        mock_db.close.assert_not_called()  # Should not close when passed in

    @pytest.mark.asyncio
    async def test_refresh_expiring_tokens_success(self, service, mock_db, mock_user_expiring):
        """Test successful token refresh for expiring users."""
        # Mock database query result
        mock_result = Mock()
        mock_result.all.return_value = [mock_user_expiring]
        mock_db.exec.return_value = mock_result

        # Mock WHOOP OAuth refresh
        mock_whoop_oauth = AsyncMock()
        mock_whoop_oauth.refresh_access_token.return_value = {
            "access_token": "new_access_token",
            "refresh_token": "new_refresh_token",
            "expires_in": 3600
        }

        with patch("token_refresh_service.whoop_oauth", mock_whoop_oauth):
            # Execute
            stats = await service.refresh_expiring_tokens(mock_db)

        # Verify stats
        assert stats["total_checked"] == 1
        assert stats["tokens_refreshed"] == 1
        assert stats["tokens_failed"] == 0

        # Verify user was updated
        assert mock_user_expiring.whoop_access_token == "new_access_token"
        assert mock_user_expiring.whoop_refresh_token == "new_refresh_token"
        assert mock_user_expiring.whoop_token_expires_at is not None

        # Verify database operations
        mock_db.add.assert_called()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_refresh_expiring_tokens_failure(self, service, mock_db, mock_user_expiring):
        """Test handling of token refresh failure."""
        # Mock database query result
        mock_result = Mock()
        mock_result.all.return_value = [mock_user_expiring]
        mock_db.exec.return_value = mock_result

        # Mock WHOOP OAuth refresh to fail
        mock_whoop_oauth = AsyncMock()
        mock_whoop_oauth.refresh_access_token.side_effect = Exception("Invalid refresh token")

        with patch("token_refresh_service.whoop_oauth", mock_whoop_oauth):
            # Execute
            stats = await service.refresh_expiring_tokens(mock_db)

        # Verify stats
        assert stats["total_checked"] == 1
        assert stats["tokens_refreshed"] == 0
        assert stats["tokens_failed"] == 1

        # Verify user was marked as disconnected
        assert mock_user_expiring.whoop_connected == False

    @pytest.mark.asyncio
    async def test_refresh_expiring_tokens_multiple_users(self, service, mock_db, mock_user_expiring):
        """Test refresh with multiple users, some succeed and some fail."""
        # Create second user
        user2 = User(
            id=3,
            username="testuser3",
            email="test3@example.com",
            whoop_user_id="whoop789",
            whoop_access_token="old_access_token",
            whoop_refresh_token="refresh_token_789",
            whoop_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            whoop_connected=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        # Mock database query result
        mock_result = Mock()
        mock_result.all.return_value = [mock_user_expiring, user2]
        mock_db.exec.return_value = mock_result

        # Mock WHOOP OAuth refresh - first succeeds, second fails
        mock_whoop_oauth = AsyncMock()
        mock_whoop_oauth.refresh_access_token.side_effect = [
            {
                "access_token": "new_access_token",
                "refresh_token": "new_refresh_token",
                "expires_in": 3600
            },
            Exception("Invalid refresh token")
        ]

        with patch("token_refresh_service.whoop_oauth", mock_whoop_oauth):
            # Execute
            stats = await service.refresh_expiring_tokens(mock_db)

        # Verify stats
        assert stats["total_checked"] == 2
        assert stats["tokens_refreshed"] == 1
        assert stats["tokens_failed"] == 1

    @pytest.mark.asyncio
    async def test_refresh_user_token_no_refresh_token(self, service, mock_db, mock_user_no_refresh_token):
        """Test _refresh_user_token when user has no refresh token."""
        mock_whoop_oauth = AsyncMock()

        with pytest.raises(ValueError, match="User has no refresh token"):
            await service._refresh_user_token(mock_user_no_refresh_token, mock_db, mock_whoop_oauth)

        # Verify user was marked as disconnected
        assert mock_user_no_refresh_token.whoop_connected == False
        mock_db.add.assert_called()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_refresh_user_token_expired_refresh_token(self, service, mock_db, mock_user_expiring):
        """Test _refresh_user_token when refresh token is expired."""
        # Mock WHOOP OAuth refresh to fail with expired token
        mock_whoop_oauth = AsyncMock()
        mock_whoop_oauth.refresh_access_token.side_effect = Exception("Token expired")

        with pytest.raises(Exception, match="Token expired"):
            await service._refresh_user_token(mock_user_expiring, mock_db, mock_whoop_oauth)

        # Verify user was marked as disconnected
        assert mock_user_expiring.whoop_connected == False
        mock_db.add.assert_called()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_refresh_user_token_with_token_rotation(self, service, mock_db, mock_user_expiring):
        """Test _refresh_user_token when WHOOP rotates the refresh token."""
        # Mock WHOOP OAuth refresh with new refresh token
        mock_whoop_oauth = AsyncMock()
        mock_whoop_oauth.refresh_access_token.return_value = {
            "access_token": "new_access_token",
            "refresh_token": "rotated_refresh_token",
            "expires_in": 3600
        }

        # Execute
        await service._refresh_user_token(mock_user_expiring, mock_db, mock_whoop_oauth)

        # Verify both tokens were updated
        assert mock_user_expiring.whoop_access_token == "new_access_token"
        assert mock_user_expiring.whoop_refresh_token == "rotated_refresh_token"
        assert mock_user_expiring.whoop_connected == True
        mock_db.add.assert_called()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_refresh_user_token_no_expires_in(self, service, mock_db, mock_user_expiring):
        """Test _refresh_user_token when expires_in is not provided."""
        # Mock WHOOP OAuth refresh without expires_in
        mock_whoop_oauth = AsyncMock()
        mock_whoop_oauth.refresh_access_token.return_value = {
            "access_token": "new_access_token"
        }

        # Execute
        await service._refresh_user_token(mock_user_expiring, mock_db, mock_whoop_oauth)

        # Verify default expiration (1 hour) was set
        assert mock_user_expiring.whoop_access_token == "new_access_token"
        assert mock_user_expiring.whoop_token_expires_at is not None
        # Should be approximately 1 hour from now
        time_diff = mock_user_expiring.whoop_token_expires_at - datetime.now(timezone.utc)
        assert 3500 < time_diff.total_seconds() < 3700  # Allow some margin

    def test_find_expiring_tokens(self, service, mock_db, mock_user_expiring):
        """Test _find_expiring_tokens query logic."""
        # Mock database query result
        mock_result = Mock()
        mock_result.all.return_value = [mock_user_expiring]
        mock_db.exec.return_value = mock_result

        # Execute
        users = service._find_expiring_tokens(mock_db)

        # Verify
        assert len(users) == 1
        assert users[0].id == mock_user_expiring.id
        mock_db.exec.assert_called_once()

    def test_find_expiring_tokens_empty(self, service, mock_db):
        """Test _find_expiring_tokens when no users found."""
        # Mock empty database query result
        mock_result = Mock()
        mock_result.all.return_value = []
        mock_db.exec.return_value = mock_result

        # Execute
        users = service._find_expiring_tokens(mock_db)

        # Verify
        assert len(users) == 0
        mock_db.exec.assert_called_once()

    def test_service_initialization(self):
        """Test TokenRefreshService initialization."""
        service = TokenRefreshService(refresh_before_hours=48)
        assert service.refresh_before_hours == 48

    def test_get_token_refresh_service_singleton(self):
        """Test get_token_refresh_service returns singleton instance."""
        service1 = get_token_refresh_service()
        service2 = get_token_refresh_service()
        assert service1 is service2

    @pytest.mark.asyncio
    async def test_refresh_expiring_tokens_with_none_db(self, service):
        """Test refresh_expiring_tokens creates its own DB session when None is passed."""
        mock_session = Mock()
        mock_result = Mock()
        mock_result.all.return_value = []
        mock_session.exec.return_value = mock_result
        mock_session.close = Mock()

        with patch("token_refresh_service.get_db_session", return_value=mock_session):
            # Execute with None db
            stats = await service.refresh_expiring_tokens(None)

        # Verify session was created and closed
        assert stats["total_checked"] == 0
        mock_session.close.assert_called_once()
