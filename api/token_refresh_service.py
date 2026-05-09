"""
Token refresh service for proactively refreshing WHOOP OAuth tokens.

This service runs as a background scheduled task using APScheduler to ensure
users' WHOOP access tokens remain valid for the evaluation engine.
"""
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import structlog
from sqlmodel import Session, select

from auth import whoop_oauth, WhoopOAuth
from database import get_db_session
from db.models import User

logger = structlog.get_logger()


class TokenRefreshService:
    """Service for refreshing expiring WHOOP OAuth tokens."""

    def __init__(self, refresh_before_hours: int = 24):
        """
        Initialize the token refresh service.

        Args:
            refresh_before_hours: Refresh tokens this many hours before expiration
        """
        self.refresh_before_hours = refresh_before_hours
        logger.info(
            "token_refresh_service_initialized",
            refresh_before_hours=refresh_before_hours
        )

    async def refresh_expiring_tokens(self, db: Optional[Session] = None) -> dict:
        """
        Check and refresh all expiring WHOOP tokens.

        Args:
            db: Optional database session. If not provided, one will be created.

        Returns:
            Dictionary with statistics about the refresh operation
        """
        logger.info("token_refresh_job_started")

        should_close_db = db is None
        if should_close_db:
            db = get_db_session()

        try:
            # Find users with expiring tokens
            expiring_users = self._find_expiring_tokens(db)

            if not expiring_users:
                logger.info("no_tokens_need_refresh")
                return {
                    "total_checked": 0,
                    "tokens_refreshed": 0,
                    "tokens_failed": 0,
                    "tokens_expired": 0
                }

            logger.info(
                "found_expiring_tokens",
                count=len(expiring_users)
            )

            # Refresh each user's token
            stats = {
                "total_checked": len(expiring_users),
                "tokens_refreshed": 0,
                "tokens_failed": 0,
                "tokens_expired": 0
            }

            for user in expiring_users:
                try:
                    await self._refresh_user_token(user, db, whoop_oauth)
                    stats["tokens_refreshed"] += 1
                    logger.info(
                        "token_refreshed_successfully",
                        user_id=user.id,
                        username=user.username
                    )
                except Exception as e:
                    stats["tokens_failed"] += 1
                    logger.error(
                        "token_refresh_failed",
                        user_id=user.id,
                        username=user.username,
                        error=str(e)
                    )

            logger.info(
                "token_refresh_job_completed",
                **stats
            )

            return stats

        except Exception as e:
            logger.error(
                "token_refresh_job_error",
                error=str(e)
            )
            raise
        finally:
            if should_close_db:
                db.close()

    def _find_expiring_tokens(self, db: Session) -> List[User]:
        """
        Find users with tokens expiring soon or already expired.

        Args:
            db: Database session

        Returns:
            List of users with expiring tokens
        """
        # Calculate threshold time
        threshold = datetime.now(timezone.utc) + timedelta(hours=self.refresh_before_hours)

        # Query for users with connected WHOOP and expiring tokens
        statement = select(User).where(
            User.whoop_connected == True,
            User.whoop_refresh_token.isnot(None),
            User.whoop_token_expires_at.isnot(None),
            User.whoop_token_expires_at < threshold
        )

        users = db.exec(statement).all()
        return list(users)

    @staticmethod
    async def _refresh_user_token(user: User, db: Session, whoop_oauth: WhoopOAuth) -> None:
        """
        Refresh a single user's WHOOP access token.

        Args:
            user: User whose token needs refresh
            db: Database session

        Raises:
            Exception: If token refresh fails
        """
        if not user.whoop_refresh_token:
            logger.warning(
                "user_missing_refresh_token",
                user_id=user.id,
                username=user.username
            )
            # Mark as disconnected since we can't refresh
            user.whoop_connected = False
            db.add(user)
            db.commit()
            raise ValueError("User has no refresh token")

        try:
            # Call WHOOP API to refresh token
            token_data = await whoop_oauth.refresh_access_token(user.whoop_refresh_token)

            # Update user with new tokens
            user.whoop_access_token = token_data["access_token"]

            # Update refresh token if provided (some OAuth providers rotate refresh tokens)
            if "refresh_token" in token_data:
                user.whoop_refresh_token = token_data["refresh_token"]

            # Calculate expiration time
            if "expires_in" in token_data:
                expires_in_seconds = token_data["expires_in"]
                user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in_seconds)
            else:
                # Default to 1 hour if not provided
                user.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

            user.updated_at = datetime.now(timezone.utc)

            db.add(user)
            db.commit()

            logger.info(
                "user_token_updated",
                user_id=user.id,
                username=user.username,
                expires_at=user.whoop_token_expires_at.isoformat()
            )

        except Exception as e:
            logger.error(
                "failed_to_refresh_user_token",
                user_id=user.id,
                username=user.username,
                error=str(e)
            )

            # If refresh token is invalid/expired, mark user as disconnected
            if "invalid" in str(e).lower() or "expired" in str(e).lower():
                user.whoop_connected = False
                user.updated_at = datetime.now(timezone.utc)
                db.add(user)
                db.commit()
                logger.warning(
                    "user_marked_as_disconnected",
                    user_id=user.id,
                    username=user.username,
                    reason="invalid_or_expired_refresh_token"
                )

            raise


# Global service instance
_token_refresh_service: TokenRefreshService | None = None


def get_token_refresh_service() -> TokenRefreshService:
    """Get or create the global token refresh service instance."""
    global _token_refresh_service
    if _token_refresh_service is None:
        _token_refresh_service = TokenRefreshService()
    return _token_refresh_service
