"""
Unit tests for the generic evaluation pipeline.

Tests extraction, aggregation, unit conversion, and comparison.

Usage:
    cd evaluator
    uv run pytest tests/test_evaluation_methods.py -v
"""

from unittest.mock import Mock
from typing import Optional

import pytest

from tasks import (
    extract_metric_values,
    apply_aggregation,
    convert_unit,
    compare,
    matches_sport_filter,
)


# =====================================================================
# Test helpers
# =====================================================================

def create_workout(
    sport_name="Running",
    start="2024-01-01T10:00:00Z",
    end="2024-01-01T11:00:00Z",
    score_state="SCORED",
    distance_meter=None,
    kilojoule=None,
    zone_four_milli=0,
    zone_five_milli=0,
):
    """Create a mock workout object matching the generated client shape."""
    workout = Mock()
    workout.start = start
    workout.end = end
    workout.sport_name = sport_name
    workout.score_state = score_state

    def mock_get(key, default=None):
        return getattr(workout, key, default)
    workout.get = mock_get

    if score_state == "SCORED":
        workout.score = Mock()
        workout.score.distance_meter = distance_meter
        workout.score.kilojoule = kilojoule
        workout.score.zone_durations = Mock()
        workout.score.zone_durations.zone_four_milli = zone_four_milli
        workout.score.zone_durations.zone_five_milli = zone_five_milli
    else:
        workout.score = None

    return workout


# =====================================================================
# Fixtures
# =====================================================================

@pytest.fixture
def running_workouts():
    return [
        create_workout(
            start="2024-01-01T10:00:00Z",
            end="2024-01-01T10:30:00Z",
            sport_name="Running",
            distance_meter=5000.0,
            kilojoule=1500.0,
            zone_four_milli=300000,
            zone_five_milli=0,
        ),
        create_workout(
            start="2024-01-02T10:00:00Z",
            end="2024-01-02T11:00:00Z",
            sport_name="Running",
            distance_meter=10000.0,
            kilojoule=2500.0,
            zone_four_milli=1200000,
            zone_five_milli=300000,
        ),
    ]


@pytest.fixture
def cycling_workouts():
    return [
        create_workout(
            start="2024-01-03T10:00:00Z",
            end="2024-01-03T11:30:00Z",
            sport_name="Cycling",
            distance_meter=25000.0,
            kilojoule=2000.0,
            zone_four_milli=600000,
            zone_five_milli=0,
        )
    ]


@pytest.fixture
def strength_workouts():
    return [
        create_workout(
            start="2024-01-04T10:00:00Z",
            end="2024-01-04T10:45:00Z",
            sport_name="Functional Fitness",
            kilojoule=800.0,
            zone_four_milli=300000,
        ),
        create_workout(
            start="2024-01-05T10:00:00Z",
            end="2024-01-05T11:00:00Z",
            sport_name="Weightlifting",
            kilojoule=900.0,
            zone_four_milli=300000,
        ),
    ]


@pytest.fixture
def mixed_workouts(running_workouts, cycling_workouts, strength_workouts):
    return running_workouts + cycling_workouts + strength_workouts


@pytest.fixture
def recovery_records():
    return [
        {"score": {"recovery_score": 72}},
        {"score": {"recovery_score": 85}},
        {"score": {"recovery_score": 45}},
        {"score": {"recovery_score": 91}},
    ]


@pytest.fixture
def sleep_records():
    return [
        {"score": {"sleep_performance_percentage": 80, "total_in_bed_time_milli": 28800000}},  # 8 hrs
        {"score": {"sleep_performance_percentage": 65, "total_in_bed_time_milli": 25200000}},  # 7 hrs
        {"score": {"sleep_performance_percentage": 90, "total_in_bed_time_milli": 32400000}},  # 9 hrs
    ]


# =====================================================================
# Tests: matches_sport_filter
# =====================================================================

class TestSportFilter:
    def test_none_filter_matches_all(self):
        assert matches_sport_filter("Running", None) is True
        assert matches_sport_filter("Cycling", None) is True
        assert matches_sport_filter(None, None) is True

    def test_running_filter(self):
        assert matches_sport_filter("Running", "running") is True
        assert matches_sport_filter("Trail Run", "running") is True
        assert matches_sport_filter("Cycling", "running") is False

    def test_cycling_filter(self):
        assert matches_sport_filter("Cycling", "cycling") is True
        assert matches_sport_filter("Mountain Biking", "cycling") is True
        assert matches_sport_filter("Running", "cycling") is False

    def test_strength_filter(self):
        assert matches_sport_filter("Strength Training", "strength") is True
        assert matches_sport_filter("Weightlifting", "strength") is True
        assert matches_sport_filter("Functional Fitness", "strength") is True
        assert matches_sport_filter("Resistance Training", "strength") is True
        assert matches_sport_filter("Lifting", "strength") is True
        assert matches_sport_filter("Running", "strength") is False

    def test_none_sport_name(self):
        assert matches_sport_filter(None, "running") is False


# =====================================================================
# Tests: extract_metric_values
# =====================================================================

class TestExtractMetricValues:

    # -- Workout metrics --

    def test_distance_meter_with_sport_filter(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "distance_meter", "running")
        assert values == [5000.0, 10000.0]

    def test_distance_meter_wrong_sport(self, cycling_workouts):
        values = extract_metric_values(cycling_workouts, "workout", "distance_meter", "running")
        assert values == []

    def test_duration_seconds(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "duration_seconds", "running")
        assert values == [1800.0, 3600.0]  # 30min, 60min

    def test_session_count(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "session_count", "running")
        assert values == [1.0, 1.0]

    def test_session_count_no_filter(self, mixed_workouts):
        values = extract_metric_values(mixed_workouts, "workout", "session_count", None)
        assert len(values) == 5

    def test_kilojoule_no_filter(self, mixed_workouts):
        values = extract_metric_values(mixed_workouts, "workout", "kilojoule", None)
        assert sum(values) == 7700.0  # 1500+2500+2000+800+900

    def test_high_zone_duration_ms(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "high_zone_duration_ms", None)
        # Run 1: 300000, Run 2: 1200000+300000=1500000
        assert values == [300000.0, 1500000.0]

    def test_missing_score(self):
        workouts = [create_workout(sport_name="Running", score_state="PENDING_SCORE")]
        values = extract_metric_values(workouts, "workout", "distance_meter", "running")
        assert values == []

    def test_missing_distance(self):
        workouts = [create_workout(sport_name="Running", distance_meter=None)]
        values = extract_metric_values(workouts, "workout", "distance_meter", "running")
        assert values == []

    # -- Recovery metrics --

    def test_recovery_score(self, recovery_records):
        values = extract_metric_values(recovery_records, "recovery", "recovery_score", None)
        assert values == [72.0, 85.0, 45.0, 91.0]

    def test_recovery_empty(self):
        values = extract_metric_values([], "recovery", "recovery_score", None)
        assert values == []

    # -- Sleep metrics --

    def test_sleep_performance(self, sleep_records):
        values = extract_metric_values(sleep_records, "sleep", "sleep_performance_percentage", None)
        assert values == [80.0, 65.0, 90.0]

    def test_sleep_total_time(self, sleep_records):
        values = extract_metric_values(sleep_records, "sleep", "total_in_bed_time_milli", None)
        assert values == [28800000.0, 25200000.0, 32400000.0]


# =====================================================================
# Tests: apply_aggregation
# =====================================================================

class TestApplyAggregation:
    def test_sum(self):
        assert apply_aggregation([1, 2, 3], "sum") == 6.0

    def test_average(self):
        assert apply_aggregation([10, 20, 30], "average") == 20.0

    def test_count(self):
        assert apply_aggregation([1, 1, 1, 1], "count") == 4.0

    def test_max(self):
        assert apply_aggregation([5, 3, 8, 1], "max") == 8.0

    def test_min(self):
        assert apply_aggregation([5, 3, 8, 1], "min") == 1.0

    def test_count_above(self):
        assert apply_aggregation([72, 85, 45, 91], "count_above", threshold=66) == 3.0

    def test_count_above_zero_threshold(self):
        assert apply_aggregation([0, 1, 2], "count_above", threshold=0) == 3.0

    def test_empty_returns_none(self):
        assert apply_aggregation([], "sum") is None


# =====================================================================
# Tests: convert_unit
# =====================================================================

class TestConvertUnit:
    def test_meters_to_km(self):
        assert convert_unit(15000, "distance", "km") == 15.0

    def test_meters_to_miles(self):
        assert abs(convert_unit(15000, "distance", "mi") - 9.32) < 0.01

    def test_seconds_to_minutes(self):
        assert convert_unit(5400, "duration", "minutes") == 90.0

    def test_seconds_to_hours(self):
        assert convert_unit(5400, "duration", "hours") == 1.5

    def test_ms_to_minutes(self):
        assert convert_unit(1800000, "duration_ms", "minutes") == 30.0

    def test_kj_to_kcal(self):
        assert abs(convert_unit(4000, "energy", "kcal") - 956.024) < 0.01

    def test_count_sessions(self):
        assert convert_unit(3, "count", "sessions") == 3.0

    def test_score_percent(self):
        assert convert_unit(85.0, "score", "%") == 85.0

    def test_unknown_unit_returns_raw(self):
        assert convert_unit(100, "distance", "furlongs") == 100


# =====================================================================
# Tests: compare
# =====================================================================

class TestCompare:
    def test_gte_true(self):
        assert compare(10, 10, "gte") is True
        assert compare(11, 10, "gte") is True

    def test_gte_false(self):
        assert compare(9, 10, "gte") is False

    def test_lte_true(self):
        assert compare(10, 10, "lte") is True
        assert compare(9, 10, "lte") is True

    def test_lte_false(self):
        assert compare(11, 10, "lte") is False

    def test_default_is_gte(self):
        assert compare(10, 10, "unknown") is True


# =====================================================================
# Integration tests: full pipeline for each preset
# =====================================================================

class TestFullPipeline:
    """End-to-end tests for each preset using extract → aggregate → convert → compare."""

    def test_running_distance_km(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "distance_meter", "running")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "distance", "km")
        assert converted == 15.0
        assert compare(converted, 15.0, "gte") is True
        assert compare(converted, 15.1, "gte") is False

    def test_running_distance_miles(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "distance_meter", "running")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "distance", "mi")
        assert compare(converted, 9.0, "gte") is True
        assert compare(converted, 9.5, "gte") is False

    def test_running_duration_minutes(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "duration_seconds", "running")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "duration", "minutes")
        assert converted == 90.0
        assert compare(converted, 90.0, "gte") is True
        assert compare(converted, 91.0, "gte") is False

    def test_running_duration_hours(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "duration_seconds", "running")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "duration", "hours")
        assert converted == 1.5
        assert compare(converted, 1.5, "gte") is True
        assert compare(converted, 1.6, "gte") is False

    def test_cycling_distance_km(self, cycling_workouts):
        values = extract_metric_values(cycling_workouts, "workout", "distance_meter", "cycling")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "distance", "km")
        assert converted == 25.0
        assert compare(converted, 25.0, "gte") is True
        assert compare(converted, 25.1, "gte") is False

    def test_cycling_duration_minutes(self, cycling_workouts):
        values = extract_metric_values(cycling_workouts, "workout", "duration_seconds", "cycling")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "duration", "minutes")
        assert converted == 90.0

    def test_strength_sessions(self, strength_workouts):
        values = extract_metric_values(strength_workouts, "workout", "session_count", "strength")
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "count", "sessions")
        assert converted == 2.0
        assert compare(converted, 2.0, "gte") is True
        assert compare(converted, 3.0, "gte") is False

    def test_strength_keywords(self):
        keywords = ["Strength Training", "Weightlifting", "Weight Training",
                     "Resistance Training", "Functional Fitness", "Lifting"]
        for kw in keywords:
            workouts = [create_workout(sport_name=kw, kilojoule=800.0)]
            values = extract_metric_values(workouts, "workout", "session_count", "strength")
            assert values == [1.0], f"Failed for: {kw}"

    def test_recovery_score_average(self, recovery_records):
        values = extract_metric_values(recovery_records, "recovery", "recovery_score", None)
        actual = apply_aggregation(values, "average")
        converted = convert_unit(actual, "score", "%")
        assert abs(converted - 73.25) < 0.01
        assert compare(converted, 70.0, "gte") is True
        assert compare(converted, 80.0, "gte") is False

    def test_sleep_score_average(self, sleep_records):
        values = extract_metric_values(sleep_records, "sleep", "sleep_performance_percentage", None)
        actual = apply_aggregation(values, "average")
        converted = convert_unit(actual, "score", "%")
        assert abs(converted - 78.33) < 0.01

    def test_heart_rate_zones_minutes(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "high_zone_duration_ms", None)
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "duration_ms", "minutes")
        assert converted == 30.0
        assert compare(converted, 30.0, "gte") is True
        assert compare(converted, 31.0, "gte") is False

    def test_calories_burned_kcal(self, running_workouts):
        values = extract_metric_values(running_workouts, "workout", "kilojoule", None)
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "energy", "kcal")
        assert abs(converted - 956.024) < 0.01
        assert compare(converted, 956.0, "gte") is True
        assert compare(converted, 960.0, "gte") is False

    def test_calories_mixed_workouts(self, mixed_workouts):
        values = extract_metric_values(mixed_workouts, "workout", "kilojoule", None)
        actual = apply_aggregation(values, "sum")
        converted = convert_unit(actual, "energy", "kcal")
        # 7700 kJ * 0.239006 ≈ 1840.35
        assert compare(converted, 1840.0, "gte") is True
        assert compare(converted, 1850.0, "gte") is False

    def test_empty_workouts(self):
        values = extract_metric_values([], "workout", "distance_meter", "running")
        actual = apply_aggregation(values, "sum")
        assert actual is None

    def test_no_matching_sport(self, cycling_workouts):
        values = extract_metric_values(cycling_workouts, "workout", "distance_meter", "running")
        actual = apply_aggregation(values, "sum")
        assert actual is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
