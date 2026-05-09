# Evaluator Tests

Comprehensive unit tests for the pledge evaluation methods.

## Structure

```
tests/
├── __init__.py              # Package initialization
├── __main__.py              # Main entry point for running tests
├── test_evaluation_methods.py  # Unit tests for evaluation methods
└── README.md                # This file
```

## Running Tests

### All Tests

```bash
# Using pytest directly
uv run pytest tests/ -v
```

### Specific Test File

```bash
uv run pytest tests/test_evaluation_methods.py -v
```

### Single Test

```bash
uv run pytest tests/test_evaluation_methods.py::test_running_distance_success_km -v
```

### With Coverage

```bash
uv run pytest tests/ --cov=tasks --cov-report=html
```

## Test Coverage

### Evaluation Methods Tested

- ✅ **evaluate_running_distance** - Distance-based running goals (km, mi, m)
- ✅ **evaluate_running_duration** - Time-based running goals (minutes, hours, sessions)
- ✅ **evaluate_cycling_distance** - Distance-based cycling goals
- ✅ **evaluate_cycling_duration** - Time-based cycling goals
- ✅ **evaluate_strength_training_sessions** - Session-based strength training
- ✅ **evaluate_heart_rate_zones** - High-intensity heart rate zone time
- ✅ **evaluate_calories_burned** - Total calorie expenditure (kcal, kJ)
- ⏸️ **evaluate_recovery_score** - Stubbed (requires API endpoint)
- ⏸️ **evaluate_sleep_score** - Stubbed (not implemented)

### Test Categories

1. **Dispatcher Tests (2 tests)**
   - Routing to correct evaluation method
   - Unknown criterion handling

2. **Running Distance (6 tests)**
   - Unit conversions (km, miles, meters)
   - No workouts
   - Wrong workout type filtering
   - Missing distance data

3. **Running Duration (4 tests)**
   - Time-based (minutes, hours)
   - Session counting
   - No workouts

4. **Cycling Distance (3 tests)**
   - Unit conversions
   - Workout type filtering

5. **Cycling Duration (2 tests)**
   - Time-based and session counting

6. **Strength Training (3 tests)**
   - Session counting
   - Keyword detection (6 variants)
   - Workout type filtering

7. **Heart Rate Zones (4 tests)**
   - Time in zones 4-5
   - Mixed workout types
   - No workouts

8. **Calories Burned (4 tests)**
   - Unit conversions (kcal, kJ)
   - Mixed workout types
   - No workouts

9. **Edge Cases (3 tests)**
   - Workouts without scores
   - Null sport names
   - Unknown units (defaults)

**Total: 31 tests, all passing ✅**

## Adding New Tests

1. Add test functions to `test_evaluation_methods.py`
2. Use the `create_workout()` helper to create mock workout data
3. Follow the naming convention: `test_<method>_<scenario>`
4. Include docstrings explaining what the test validates

Example:

```python
def test_running_distance_success_km(self, running_workouts):
    """Test running distance evaluation with target in kilometers."""
    result = evaluate_running_distance(running_workouts, 15.0, "km")
    assert result is True
```

## CI/CD Integration

Tests can be integrated into CI/CD pipelines:

```yaml
# GitHub Actions example
- name: Run tests
  run: |
    cd evaluator
    uv run python -m tests
```
