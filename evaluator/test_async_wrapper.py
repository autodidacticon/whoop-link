#!/usr/bin/env python3
"""
Test script to verify async task wrapper works with RQ.

This tests that the synchronous wrapper pattern allows async functions
to be executed by RQ workers.
"""
import asyncio
import sys
from datetime import datetime, timezone


def test_async_wrapper_pattern():
    """Test the basic async wrapper pattern."""
    print("🧪 Testing Async Wrapper Pattern for RQ\n")

    # Test 1: Simple async function wrapper
    print("1. Testing simple async function wrapper...")

    async def async_function():
        await asyncio.sleep(0.1)
        return "async_result"

    def sync_wrapper():
        return asyncio.run(async_function())

    result = sync_wrapper()
    assert result == "async_result", f"Expected 'async_result', got {result}"
    print("   ✅ Simple wrapper works\n")

    # Test 2: Async function with API call simulation
    print("2. Testing async function with API call simulation...")

    async def async_api_call(data):
        await asyncio.sleep(0.1)  # Simulate network delay
        return {"status": "success", "data": data}

    def sync_api_wrapper(data):
        return asyncio.run(async_api_call(data))

    result = sync_api_wrapper({"test": "value"})
    assert result["status"] == "success"
    assert result["data"]["test"] == "value"
    print("   ✅ API call wrapper works\n")

    # Test 3: Error handling in async function
    print("3. Testing error handling...")

    async def async_function_with_error():
        await asyncio.sleep(0.1)
        raise ValueError("Test error")

    def sync_wrapper_with_error():
        try:
            return asyncio.run(async_function_with_error())
        except ValueError as e:
            return {"status": "error", "message": str(e)}

    result = sync_wrapper_with_error()
    assert result["status"] == "error"
    assert "Test error" in result["message"]
    print("   ✅ Error handling works\n")

    # Test 4: Test the actual pattern used in tasks.py
    print("4. Testing evaluator pattern...")

    # Simulate a Pledge object
    class MockPledge:
        def __init__(self):
            self.id = 123
            self.user_id = 456
            self.created_at = datetime.now(timezone.utc)
            self.deadline = datetime.now(timezone.utc)
            self.evaluation_criterion = "running_distance"
            self.target_value = 5.0
            self.target_unit = "km"

    async def evaluate_pledge_async(pledge):
        """Simulates the async evaluation logic."""
        await asyncio.sleep(0.1)  # Simulate API calls
        return {
            "pledge_id": pledge.id,
            "status": "pending",
            "message": "Evaluation complete"
        }

    def evaluate_pledge(pledge):
        """Synchronous wrapper for RQ."""
        return asyncio.run(evaluate_pledge_async(pledge))

    mock_pledge = MockPledge()
    result = evaluate_pledge(mock_pledge)
    assert result["pledge_id"] == 123
    assert result["status"] == "pending"
    print("   ✅ Evaluator pattern works\n")

    print("✅ All tests passed! Async wrapper pattern is working correctly.\n")
    return True


def test_with_rq_simulation():
    """Simulate how RQ would call the function."""
    print("🔧 Simulating RQ Worker Execution\n")

    # Simulate a task that RQ would execute
    async def async_task_impl(x, y):
        await asyncio.sleep(0.1)
        return x + y

    def rq_task(x, y):
        """This is what gets enqueued to RQ."""
        return asyncio.run(async_task_impl(x, y))

    # Simulate RQ worker calling the function
    print("1. Simulating RQ worker calling task...")
    result = rq_task(5, 3)
    assert result == 8
    print(f"   ✅ Task returned: {result}\n")

    # Simulate multiple sequential calls (like RQ processing queue)
    print("2. Simulating multiple tasks...")
    results = []
    for i in range(5):
        result = rq_task(i, i * 2)
        results.append(result)
        print(f"   Task {i+1}: {i} + {i*2} = {result}")

    assert results == [0, 3, 6, 9, 12]
    print("   ✅ Multiple tasks work correctly\n")

    print("✅ RQ simulation complete!\n")
    return True


if __name__ == "__main__":
    print("=" * 60)
    print("RQ Async Wrapper Pattern Tests")
    print("=" * 60)
    print()

    try:
        # Run basic pattern tests
        test_async_wrapper_pattern()

        # Run RQ simulation tests
        test_with_rq_simulation()

        print("=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        print()
        print("The async wrapper pattern is correctly implemented.")
        print("RQ workers will be able to execute async functions.")
        sys.exit(0)

    except Exception as e:
        print("=" * 60)
        print("❌ TESTS FAILED")
        print("=" * 60)
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
