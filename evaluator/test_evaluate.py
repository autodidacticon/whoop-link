#!/usr/bin/env python3
"""
Test script for evaluate_pledge function.

Fetches an active pledge from the API and evaluates it.

Usage:
    cd evaluator
    uv run python test_evaluate.py
"""
import asyncio
import os
from dotenv import load_dotenv
import pledge_api as pledge_api
from tasks import evaluate_pledge


async def main():
    """Fetch a pledge and test evaluation."""
    # Load environment variables
    load_dotenv()

    api_host = os.getenv("API_BASE_URL", "http://localhost:8000/v1")
    bearer_token = os.getenv("BEARER_TOKEN")

    if not bearer_token:
        print("❌ Error: BEARER_TOKEN not found in .env")
        print("   Run: cd ../api && uv run python scripts/generate_evaluator_token.py")
        return

    print("=" * 80)
    print("Testing evaluate_pledge Function")
    print("=" * 80)
    print()

    # Configure API client
    configuration = pledge_api.Configuration(
        host=api_host,
        access_token=bearer_token
    )

    async with pledge_api.ApiClient(configuration) as api_client:
        pledges_api = pledge_api.PledgesApi(api_client)

        # Fetch active pledges
        print(f"📡 Fetching active pledges from {api_host}...")
        try:
            response = await pledges_api.list_pledges(
                user_id=7,
                page=1,
                limit=1,
                status="active"
            )
        except Exception as e:
            print(f"❌ Error fetching pledges: {e}")
            print()
            print("Make sure the API is running:")
            print("  cd ../api && uv run uvicorn main:app --reload")
            return

        if not response.pledges or len(response.pledges) == 0:
            print("❌ No active pledges found in database")
            print()
            print("Create some test pledges:")
            print("  cd ../api && docker compose --profile seed up")
            return

        pledge = response.pledges[0]
        print(f"✓ Found active pledge (ID: {pledge.id})")
        print()

        # Print pledge details
        print("Pledge Details:")
        print(f"  ID:         {pledge.id}")
        print(f"  User ID:    {pledge.user_id}")
        print(f"  Task:       {pledge.task_description}")
        print(f"  Criterion:  {pledge.evaluation_criterion}")
        print(f"  Target:     {pledge.target_value} {pledge.target_unit}")
        print(f"  Deadline:   {pledge.deadline}")
        print(f"  Status:     {pledge.status}")
        print(f"  Amount:     ${pledge.amount}")
        print()

        # Evaluate pledge
        print("-" * 80)
        print("🔍 Evaluating pledge...")
        print("-" * 80)
        print()

        try:
            result = await evaluate_pledge(pledge)

            print("Evaluation Result:")
            print(f"  Status:  {result.get('status', 'unknown')}")
            if 'message' in result:
                print(f"  Message: {result['message']}")
            if 'reason' in result:
                print(f"  Reason:  {result['reason']}")
            print()

            # Show status emoji
            status = result.get('status', 'unknown')
            if status == 'completed':
                print("✅ Pledge completed!")
            elif status == 'failed':
                print("❌ Pledge failed")
            elif status == 'pending':
                print("⏳ Pledge still pending")
            elif status == 'skipped':
                print("⏭️  Pledge skipped")
            elif status == 'error':
                print("💥 Error during evaluation")
            else:
                print(f"❓ Unknown status: {status}")

        except Exception as e:
            print(f"❌ Error during evaluation: {e}")
            import traceback
            traceback.print_exc()
            return

    print()
    print("=" * 80)
    print("Test Complete")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main(), debug=True)
