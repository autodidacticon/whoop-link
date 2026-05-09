"""
RQ scheduler script for scheduling periodic pledge fetching and evaluation.

This script sets up a scheduled job that runs fetch_and_queue_active_pledges
at regular intervals.

Usage:
    python scheduler.py
"""

import logging
import os
from redis import Redis
from rq_scheduler import Scheduler
from datetime import datetime
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    load_dotenv()
    """Start the RQ scheduler."""
    # Get Redis configuration from environment
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))

    # Connect to Redis
    redis_conn = Redis(host=redis_host, port=redis_port)

    # Create scheduler
    scheduler = Scheduler(connection=redis_conn, queue_name="evaluations")

    # Schedule the fetch task to run every 15 minutes
    # Note: In production, you might want to run this less frequently
    from tasks import fetch_and_queue_active_pledges

    scheduler.cron(
        cron_string="*/1 * * * *",  # Every 15 minutes
        func=fetch_and_queue_active_pledges,
        queue_name="evaluations"
    )

    logger.info("RQ Scheduler started")
    logger.info("Redis: %s:%s", redis_host, redis_port)
    logger.info("Scheduled task: fetch_and_queue_active_pledges (every 15 minutes)")
    logger.info("Press Ctrl+C to stop...")

    # Run the scheduler
    scheduler.run()


if __name__ == "__main__":
    main()
