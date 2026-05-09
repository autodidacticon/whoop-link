# RQ Async Task Pattern

## Problem

RQ (Redis Queue) workers expect synchronous functions, but the evaluator needs to make async API calls using `httpx` and the generated API clients. When you enqueue an `async` function directly, RQ cannot execute it and throws errors.

## Solution

Use a **synchronous wrapper pattern** with `asyncio.run()` to bridge synchronous RQ workers with async implementations.

### Pattern

```python
import asyncio
from rq import Queue

# ❌ INCORRECT - RQ cannot execute async functions directly
async def my_async_task(data):
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.example.com")
        return response.json()

# ✅ CORRECT - Synchronous wrapper for RQ
def my_task(data):
    """Synchronous wrapper for RQ workers."""
    return asyncio.run(my_async_task_impl(data))

async def my_async_task_impl(data):
    """Async implementation of the task."""
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.example.com")
        return response.json()

# Enqueue the synchronous wrapper
queue.enqueue(my_task, data)
```

## Implementation in Evaluator

### `tasks.py`

The evaluator uses this pattern for pledge evaluation:

```python
def evaluate_pledge(pledge: Pledge) -> dict:
    """
    Synchronous wrapper for RQ workers.

    RQ workers require synchronous functions, so we use asyncio.run()
    to execute the async implementation.
    """
    return asyncio.run(evaluate_pledge_async(pledge))


async def evaluate_pledge_async(pledge: Pledge) -> dict:
    """
    Async implementation of pledge evaluation.

    Makes async API calls to:
    - Fetch user data
    - Fetch WHOOP workouts
    - Update pledge status
    """
    async with pledge_api.ApiClient(configuration) as api_client:
        users_api = pledge_api.UsersApi(api_client)
        # ... async operations ...
```

### Enqueuing Tasks

```python
# In fetch_and_queue_active_pledges_async()
queue.enqueue(
    evaluate_pledge,  # ← Synchronous wrapper
    pledge,
    job_timeout='5m'
)
```

## Why This Works

1. **RQ Worker Thread**: Calls `evaluate_pledge()` (synchronous)
2. **`asyncio.run()`**: Creates new event loop and runs `evaluate_pledge_async()`
3. **Async Implementation**: Makes async API calls using `httpx`/`ApiClient`
4. **Returns Result**: Result flows back through the chain to RQ

## Benefits

- ✅ RQ workers remain synchronous (no worker modification needed)
- ✅ Task implementation can use modern async/await patterns
- ✅ Can use async HTTP clients (`httpx`, generated API clients)
- ✅ Clear separation between RQ interface and implementation
- ✅ Easy to test async logic independently

## Important Notes

### 1. Event Loop Per Task

Each call to `asyncio.run()` creates a **new event loop**. This is fine for RQ workers since each task runs independently in its own process.

### 2. Cannot Use Existing Event Loop

If a task tries to call `asyncio.run()` when an event loop is already running (e.g., in Jupyter notebooks), it will fail. This is not an issue in RQ workers.

### 3. Performance Considerations

Creating an event loop per task has minimal overhead. For long-running tasks with many async operations (like our pledge evaluations), the overhead is negligible compared to network I/O.

### 4. Alternative: Async Worker

RQ doesn't officially support async workers, but you could:
- Use **Celery** with async support (more complex setup)
- Use **Dramatiq** with async actors
- Use **arq** (async-first Redis queue)

We chose the wrapper pattern because:
- Simple to implement
- Works with existing RQ infrastructure
- No additional dependencies
- Proven pattern in production systems

## Testing

Test both the wrapper and async implementation:

```python
import asyncio
import pytest

# Test the async implementation directly
@pytest.mark.asyncio
async def test_evaluate_pledge_async():
    result = await evaluate_pledge_async(mock_pledge)
    assert result["status"] == "completed"

# Test the synchronous wrapper (what RQ calls)
def test_evaluate_pledge():
    result = evaluate_pledge(mock_pledge)
    assert result["status"] == "completed"
```

## Error Handling

Exceptions in the async implementation propagate through `asyncio.run()` to the RQ worker:

```python
async def evaluate_pledge_async(pledge: Pledge) -> dict:
    try:
        # Async operations
        pass
    except Exception as e:
        # Return error dict instead of raising
        return {
            "pledge_id": pledge.id,
            "status": "error",
            "message": str(e)
        }
```

This ensures RQ jobs complete successfully even if the evaluation encounters errors, making debugging easier through job results.

## References

- [RQ Documentation](https://python-rq.org/)
- [asyncio.run() Documentation](https://docs.python.org/3/library/asyncio-runner.html#asyncio.run)
- [Async/Await in Python](https://docs.python.org/3/library/asyncio-task.html)

## Summary

**The fix**: Wrap async functions in synchronous functions using `asyncio.run()` when enqueuing to RQ.

```python
# RQ worker calls this ↓
def sync_wrapper(data):
    return asyncio.run(async_impl(data))

async def async_impl(data):
    # Async operations here
    pass
```

This pattern is used throughout the evaluator for all tasks that need async API calls.
