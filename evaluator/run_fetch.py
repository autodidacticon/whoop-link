"""
Manual trigger script for fetching and queueing active pledges.

This script allows you to manually trigger the fetch_and_queue_active_pledges
task for testing purposes.

Usage:
    python run_fetch.py
"""
import asyncio

from tasks import fetch_and_queue_active_pledges
from dotenv import load_dotenv


async def main():
    load_dotenv()
    """Manually trigger the fetch and queue task."""
    print("Fetching active pledges and queueing evaluation tasks...")

    try:
        count = await fetch_and_queue_active_pledges()
        print(f"✓ Successfully queued {count} pledges for evaluation")
    except Exception as e:
        print(f"✗ Error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
