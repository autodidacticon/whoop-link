"""Generate mock fitness data for WHOOP Mock Service."""

from datetime import datetime, timedelta, timezone

from app.models import (
    Cycle,
    CycleScore,
    Recovery,
    RecoveryScore,
    Workout,
    WorkoutScore,
)


def generate_cycles(user_id: int, start_date: datetime, count: int = 7) -> list[Cycle]:
    """Generate mock cycle data."""
    cycles = []

    for i in range(count):
        cycle_start = start_date - timedelta(days=i + 1)
        cycle_end = start_date - timedelta(days=i)

        cycle = Cycle(
            id=1000 + i,
            user_id=user_id,
            created_at=cycle_end,
            updated_at=cycle_end,
            start=cycle_start,
            end=cycle_end,
            timezone_offset="-05:00",
            score_state="SCORED",
            score=CycleScore(
                strain=12.5 + (i * 0.5),
                kilojoule=8500 + (i * 100),
                average_heart_rate=65 + (i % 5),
                max_heart_rate=150 + (i * 2),
            ),
        )
        cycles.append(cycle)

    return cycles


def generate_recoveries(
    user_id: int, start_date: datetime, count: int = 7
) -> list[Recovery]:
    """Generate mock recovery data."""
    recoveries = []

    for i in range(count):
        recovery_date = start_date - timedelta(days=i)

        recovery = Recovery(
            cycle_id=1000 + i,
            sleep_id=2000 + i,
            user_id=user_id,
            created_at=recovery_date,
            updated_at=recovery_date,
            score_state="SCORED",
            score=RecoveryScore(
                user_calibrating=False,
                recovery_score=65.0 + (i * 2.5),
                resting_heart_rate=55 + (i % 5),
                hrv_rmssd_milli=45.0 + (i * 1.5),
                spo2_percentage=97.5 + (i * 0.1),
                skin_temp_celsius=36.5 + (i * 0.05),
            ),
        )
        recoveries.append(recovery)

    return recoveries


def generate_workouts(
    user_id: int, start_date: datetime, count: int = 5
) -> list[Workout]:
    """Generate mock workout data."""
    workouts = []

    # Sport IDs from WHOOP API (simplified)
    sport_ids = [1, 63, 44, 71, 52]  # Running, Cycling, Functional Fitness, Swimming, Walking
    sport_names = ["Running", "Cycling", "Functional Fitness", "Swimming", "Walking"]

    for i in range(count):
        workout_start = start_date - timedelta(days=i, hours=12)
        workout_end = workout_start + timedelta(minutes=45 + (i * 5))

        workout = Workout(
            id=3000 + i,
            user_id=user_id,
            created_at=workout_end,
            updated_at=workout_end,
            start=workout_start,
            end=workout_end,
            timezone_offset="-05:00",
            sport_id=sport_ids[i % len(sport_ids)],
            score_state="SCORED",
            score=WorkoutScore(
                strain=10.5 + (i * 1.2),
                average_heart_rate=135 + (i * 5),
                max_heart_rate=170 + (i * 3),
                kilojoule=2500 + (i * 200),
                percent_recorded=100.0,
                distance_meter=5000.0 + (i * 500.0) if i % 2 == 0 else None,
                altitude_gain_meter=50.0 + (i * 10.0) if i % 3 == 0 else None,
                altitude_change_meter=45.0 + (i * 8.0) if i % 3 == 0 else None,
                zone_duration={
                    "zone_zero_milli": 0,
                    "zone_one_milli": 900000,  # 15 min
                    "zone_two_milli": 1200000,  # 20 min
                    "zone_three_milli": 600000,  # 10 min
                    "zone_four_milli": 0,
                    "zone_five_milli": 0,
                },
            ),
        )
        workouts.append(workout)

    return workouts
