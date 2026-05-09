"""
RQ worker script for processing pledge evaluation tasks.

Run this script to start a worker that processes tasks from the 'evaluations' queue.

Usage:
    python worker.py
"""

import logging
import os
import signal

from redis import Redis
from rq import Worker, Queue
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    load_dotenv()
    """Start the RQ worker."""
    # Get Redis configuration from environment
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))

    # Connect to Redis
    redis_conn = Redis(host=redis_host, port=redis_port)

    # Listen to the 'evaluations' queue
    queue = Queue("evaluations", connection=redis_conn)

    # Start worker
    logger.info("Starting RQ worker for 'evaluations' queue...")
    logger.info("Redis: %s:%s", redis_host, redis_port)
    worker = Worker([queue], connection=redis_conn)

    # Register graceful shutdown handlers.
    # On SIGTERM/SIGINT, request warm shutdown so the current job
    # can finish before the worker exits.
    def _request_shutdown(signum, frame):
        sig_name = signal.Signals(signum).name
        logger.info(
            "Received %s, requesting graceful shutdown (current job will finish)...",
            sig_name,
        )
        worker.request_stop(signum, frame)

    signal.signal(signal.SIGTERM, _request_shutdown)
    signal.signal(signal.SIGINT, _request_shutdown)

    logger.info("Graceful shutdown handlers registered for SIGTERM and SIGINT")

    worker.work()
    logger.info("Worker stopped")


if __name__ == "__main__":
    main()
