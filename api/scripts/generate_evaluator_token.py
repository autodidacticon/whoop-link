#!/usr/bin/env python3
"""
Generate a long-lived JWT token for the evaluator service.

This script creates a JWT token for the evaluator service account that
can be used to authenticate API requests. The token expires in 1 year.

Usage:
    cd api
    uv run python scripts/generate_evaluator_token.py
"""
import sys
from datetime import timedelta
from pathlib import Path

# Add parent directory to path to import from api modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlmodel import Session, select

from auth import create_access_token
from database import get_db_session
from db.models import User


def generate_evaluator_token() -> str:
    """Generate a long-lived JWT token for the evaluator service."""
    db = get_db_session()

    # Get evaluator service user
    statement = select(User).where(User.username == "evaluator-service")
    evaluator = db.exec(statement).first()

    if not evaluator:
        raise ValueError(
            "Evaluator service user not found. "
            "Please run database migrations first: docker compose --profile migrate up"
        )

    # Create token with 1-year expiration
    token = create_access_token(
        data={"sub": str(evaluator.id)},
        expires_delta=timedelta(days=365)
    )

    return token


def main():
    """Main entry point."""
    try:
        token = generate_evaluator_token()

        print("=" * 80)
        print("Evaluator Service JWT Token")
        print("=" * 80)
        print()
        print("Token (valid for 1 year):")
        print(token)
        print()
        print("Add this to your evaluator/.env file:")
        print()
        print(f"API_TOKEN={token}")
        print()
        print("=" * 80)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
