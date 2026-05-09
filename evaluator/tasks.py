"""
RQ tasks for fetching and evaluating pledges.

The evaluator uses a generic pipeline driven by evaluation presets:
  fetch data → extract metric → aggregate → convert units → compare to target
"""
import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiohttp
from rq import Queue, Retry
from redis import Redis
import pledge_api
from pledge_api.models.pledge import Pledge
from pledge_api.models.pledge_status_update import PledgeStatusUpdate
from pledge_api.rest import ApiException

logger = logging.getLogger(__name__)


# =====================================================================
# Unit conversion tables
# =====================================================================

UNIT_CONVERSIONS: Dict[str, Dict[str, float]] = {
    "distance": {  # base: meters
        "km": 0.001, "kilometers": 0.001, "kilometre": 0.001, "kilometres": 0.001,
        "mi": 0.000621371, "miles": 0.000621371, "mile": 0.000621371,
        "m": 1.0, "meters": 1.0, "metre": 1.0, "metres": 1.0,
    },
    "duration": {  # base: seconds
        "minutes": 1 / 60, "minute": 1 / 60, "min": 1 / 60, "mins": 1 / 60,
        "hours": 1 / 3600, "hour": 1 / 3600, "hr": 1 / 3600, "hrs": 1 / 3600, "h": 1 / 3600,
        "seconds": 1.0, "second": 1.0, "sec": 1.0, "secs": 1.0, "s": 1.0,
    },
    "duration_ms": {  # base: milliseconds
        "minutes": 1 / 60000, "minute": 1 / 60000, "min": 1 / 60000, "mins": 1 / 60000,
        "hours": 1 / 3600000, "hour": 1 / 3600000, "hr": 1 / 3600000, "hrs": 1 / 3600000, "h": 1 / 3600000,
        "seconds": 1 / 1000, "second": 1 / 1000, "sec": 1 / 1000, "secs": 1 / 1000, "s": 1 / 1000,
    },
    "energy": {  # base: kilojoules
        "kcal": 0.239006, "calories": 0.239006, "calorie": 0.239006, "cal": 0.239006,
        "kj": 1.0, "kilojoules": 1.0, "kilojoule": 1.0,
    },
    "count": {  # base: count
        "sessions": 1.0, "session": 1.0, "workouts": 1.0, "workout": 1.0,
        "days": 1.0, "day": 1.0, "times": 1.0,
    },
    "score": {  # base: raw value (0-100)
        "%": 1.0, "percent": 1.0, "percentage": 1.0,
    },
}


# =====================================================================
# Sport filter matching
# =====================================================================

SPORT_FILTERS: Dict[str, List[str]] = {
    "running": ["run"],
    "cycling": ["cycl", "bike", "bik"],
    "strength": ["strength", "weight", "lifting", "lift", "resistance", "functional"],
}


def matches_sport_filter(sport_name: Optional[str], sport_filter: Optional[str]) -> bool:
    """Check if a workout's sport_name matches the given sport filter."""
    if sport_filter is None:
        return True
    keywords = SPORT_FILTERS.get(sport_filter, [])
    name_lower = (sport_name or "").lower()
    return any(kw in name_lower for kw in keywords)


# =====================================================================
# Generic pipeline functions (pure, testable)
# =====================================================================

def extract_metric_values(
    records: list,
    data_source: str,
    metric: str,
    sport_filter: Optional[str],
) -> List[float]:
    """
    Extract numeric metric values from data records.

    For workout records (objects from generated client), accesses attributes.
    For recovery/sleep records (dicts from HTTP), accesses via dict keys.
    """
    values: List[float] = []

    for record in records:
        if data_source == "workout":
            # Workout records are objects from the generated client
            if not matches_sport_filter(getattr(record, "sport_name", None), sport_filter):
                continue

            if metric == "distance_meter":
                if record.score and getattr(record.score, "distance_meter", None) is not None:
                    values.append(float(record.score.distance_meter))

            elif metric == "duration_seconds":
                start_str = getattr(record, "start", None)
                end_str = getattr(record, "end", None)
                if start_str and end_str:
                    start = datetime.fromisoformat(str(start_str).replace("Z", "+00:00"))
                    end = datetime.fromisoformat(str(end_str).replace("Z", "+00:00"))
                    values.append((end - start).total_seconds())

            elif metric == "session_count":
                values.append(1.0)

            elif metric == "kilojoule":
                if record.score and getattr(record.score, "kilojoule", None) is not None:
                    values.append(float(record.score.kilojoule))

            elif metric == "high_zone_duration_ms":
                if record.score and getattr(record.score, "zone_durations", None):
                    zones = record.score.zone_durations
                    z4 = getattr(zones, "zone_four_milli", 0) or 0
                    z5 = getattr(zones, "zone_five_milli", 0) or 0
                    values.append(float(z4 + z5))

        elif data_source in ("recovery", "sleep"):
            # Recovery/sleep records are dicts from HTTP
            score_data = record.get("score", {})
            if not score_data or not isinstance(score_data, dict):
                continue

            if metric == "recovery_score":
                val = score_data.get("recovery_score")
                if val is not None:
                    values.append(float(val))

            elif metric == "sleep_performance_percentage":
                val = score_data.get("sleep_performance_percentage")
                if val is not None:
                    values.append(float(val))

            elif metric == "total_in_bed_time_milli":
                val = score_data.get("total_in_bed_time_milli")
                if val is not None:
                    values.append(float(val))

    return values


def apply_aggregation(
    values: List[float],
    aggregation: str,
    threshold: Optional[float] = None,
) -> Optional[float]:
    """Aggregate a list of metric values into a single number."""
    if not values:
        return None

    if aggregation == "sum":
        return sum(values)
    elif aggregation == "average":
        return sum(values) / len(values)
    elif aggregation == "count":
        return float(len(values))
    elif aggregation == "max":
        return max(values)
    elif aggregation == "min":
        return min(values)
    elif aggregation == "count_above":
        t = threshold if threshold is not None else 0
        return float(sum(1 for v in values if v >= t))

    logger.warning("Unknown aggregation '%s', falling back to sum", aggregation)
    return sum(values)


def convert_unit(value: float, unit_type: str, target_unit: str) -> float:
    """Convert a value from its base unit to the target unit."""
    conversions = UNIT_CONVERSIONS.get(unit_type, {})
    factor = conversions.get(target_unit.lower())
    if factor is None:
        logger.warning("Unknown unit '%s' for type '%s', using raw value", target_unit, unit_type)
        return value
    return value * factor


def compare(actual: float, target: float, comparison: str) -> bool:
    """Compare actual value against target using the given operator."""
    if comparison == "lte":
        return actual <= target
    # Default: gte
    return actual >= target


# =====================================================================
# Data fetching
# =====================================================================

async def _fetch_json_records(
    api_host: str,
    bearer_token: str,
    url_path: str,
    start: datetime,
    end: datetime,
) -> List[Dict[str, Any]]:
    """
    Fetch paginated JSON records from the API (recovery, sleep endpoints).
    """
    url = f"{api_host}{url_path}"
    headers = {
        "Authorization": f"Bearer {bearer_token}",
        "Accept": "application/json",
    }
    params: Dict[str, str] = {}
    if start:
        params["start"] = start.isoformat()
    if end:
        params["end"] = end.isoformat()

    records: List[Dict[str, Any]] = []
    next_token: Optional[str] = None
    max_pages = 10

    async with aiohttp.ClientSession() as session:
        for _ in range(max_pages):
            request_params = dict(params)
            if next_token:
                request_params["nextToken"] = next_token

            async with session.get(url, headers=headers, params=request_params) as resp:
                resp.raise_for_status()
                data = await resp.json()

            page_records = data.get("records", [])
            records.extend(page_records)

            next_token = data.get("next_token")
            if not next_token:
                break

    return records


async def _fetch_presets(api_host: str, bearer_token: str) -> Dict[str, Dict[str, Any]]:
    """Fetch all evaluation presets from the API and return as dict keyed by ID."""
    url = f"{api_host}/pledges/evaluation-presets"
    headers = {
        "Authorization": f"Bearer {bearer_token}",
        "Accept": "application/json",
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as resp:
            resp.raise_for_status()
            data = await resp.json()

    return {p["id"]: p for p in data.get("presets", [])}


# =====================================================================
# Top-level RQ entry points
# =====================================================================

def fetch_and_queue_active_pledges() -> int:
    return asyncio.run(fetch_and_queue_active_pledges_async())


async def fetch_and_queue_active_pledges_async() -> int:
    """
    Fetch all active pledges and evaluation presets, then enqueue evaluation tasks.
    """
    api_host = os.getenv("API_BASE_URL", "http://localhost:8000/v1")
    bearer_token = os.getenv("BEARER_TOKEN")

    if not bearer_token:
        raise ValueError("BEARER_TOKEN environment variable must be set")

    configuration = pledge_api.Configuration(
        host=api_host,
        access_token=bearer_token
    )

    # Fetch presets once for the entire batch
    presets = await _fetch_presets(api_host, bearer_token)

    # Connect to Redis for RQ
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    redis_conn = Redis(host=redis_host, port=redis_port)
    queue = Queue("evaluations", connection=redis_conn)

    pledges_queued = 0
    page = 1

    async with pledge_api.ApiClient(configuration) as api_client:
        api_instance = pledge_api.PledgesApi(api_client)

        while True:
            try:
                response = await api_instance.list_pledges(
                    page=page,
                    limit=100,
                    status="active"
                )

                for pledge in response.pledges:
                    queue.enqueue(
                        evaluate_pledge,
                        pledge,
                        presets,
                        job_timeout="5m",
                        retry=Retry(max=3, interval=[10, 30, 60])
                    )
                    pledges_queued += 1

                if not response.pagination.has_next:
                    break

                page += 1

            except ApiException as e:
                logger.error("Exception when calling PledgesApi->list_pledges: %s", e)
                raise

    return pledges_queued


def evaluate_pledge(pledge: Pledge, presets: Dict[str, Dict[str, Any]]) -> dict:
    """
    Evaluate a pledge using the generic pipeline. Synchronous wrapper for RQ.
    """
    return asyncio.run(evaluate_pledge_async(pledge, presets))


async def evaluate_pledge_async(pledge: Pledge, presets: Dict[str, Dict[str, Any]]) -> dict:
    """
    Generic pledge evaluation:
      1. Look up preset config
      2. Fetch WHOOP data based on data_source
      3. Extract metric values (with sport filter)
      4. Aggregate values
      5. Convert units
      6. Compare to target
      7. Update pledge status if complete or past deadline
    """
    api_host = os.getenv("API_BASE_URL", "http://localhost:8000/v1")
    bearer_token = os.getenv("BEARER_TOKEN")

    if not bearer_token:
        return {"pledge_id": pledge.id, "status": "error", "message": "BEARER_TOKEN not configured"}

    # Step 1: Look up preset
    preset = presets.get(pledge.evaluation_criterion)
    if not preset:
        return {
            "pledge_id": pledge.id,
            "status": "error",
            "message": f"Unknown evaluation preset: {pledge.evaluation_criterion}",
        }

    # Determine evaluation window
    eval_start = getattr(pledge, "starts_at", None) or pledge.created_at
    eval_end = pledge.deadline

    pledge_config = pledge_api.Configuration(host=api_host, access_token=bearer_token)

    try:
        async with pledge_api.ApiClient(pledge_config) as api_client:
            users_api = pledge_api.UsersApi(api_client)
            pledges_api = pledge_api.PledgesApi(api_client)

            # Verify user has WHOOP connected
            try:
                user = await users_api.get_user_by_id(pledge.user_id)
            except Exception as e:
                return {"pledge_id": pledge.id, "status": "error", "message": f"Failed to fetch user: {e}"}

            if not user.whoop_connected:
                return {"pledge_id": pledge.id, "status": "skipped", "message": "User does not have WHOOP connected"}

            # Step 2: Fetch data based on data_source
            data_source = preset["data_source"]
            records: list = []

            try:
                if data_source == "workout":
                    records = await _fetch_workouts(users_api, pledge.user_id, eval_start, eval_end)
                elif data_source == "recovery":
                    records = await _fetch_json_records(
                        api_host, bearer_token,
                        f"/users/{pledge.user_id}/recovery",
                        eval_start, eval_end,
                    )
                elif data_source == "sleep":
                    records = await _fetch_json_records(
                        api_host, bearer_token,
                        f"/users/{pledge.user_id}/sleep",
                        eval_start, eval_end,
                    )
            except Exception as e:
                return {"pledge_id": pledge.id, "status": "error", "message": f"Failed to fetch {data_source} data: {e}"}

            # Check deadline with no data
            now = datetime.now(timezone.utc)
            if not records and now > pledge.deadline:
                try:
                    await pledges_api.patch_pledge(pledge.id, PledgeStatusUpdate(status="failed"))
                    return {"pledge_id": pledge.id, "status": "failed", "reason": f"no_{data_source}_data_before_deadline"}
                except Exception as e:
                    return {"pledge_id": pledge.id, "status": "error", "message": f"Failed to update status: {e}"}

            # Step 3-6: Generic pipeline
            values = extract_metric_values(
                records,
                data_source,
                preset["metric"],
                preset.get("sport_filter"),
            )

            actual = apply_aggregation(
                values,
                preset["aggregation"],
                preset.get("aggregation_threshold"),
            )

            if actual is None:
                if now > pledge.deadline:
                    try:
                        await pledges_api.patch_pledge(pledge.id, PledgeStatusUpdate(status="failed"))
                        return {"pledge_id": pledge.id, "status": "failed", "reason": "no_matching_data_before_deadline"}
                    except Exception as e:
                        return {"pledge_id": pledge.id, "status": "error", "message": f"Failed to update status: {e}"}
                return {"pledge_id": pledge.id, "status": "pending", "message": "No matching data yet"}

            actual_converted = convert_unit(actual, preset["unit_type"], pledge.target_unit)
            met_target = compare(actual_converted, pledge.target_value, preset["comparison"])

            # Step 7: Update status
            if met_target:
                try:
                    await pledges_api.patch_pledge(pledge.id, PledgeStatusUpdate(status="completed"))
                    return {
                        "pledge_id": pledge.id,
                        "status": "completed",
                        "actual_value": actual_converted,
                        "target_value": pledge.target_value,
                        "message": f"Goal achieved: {actual_converted:.2f} {pledge.target_unit}",
                    }
                except Exception as e:
                    return {"pledge_id": pledge.id, "status": "error", "message": f"Failed to update status: {e}"}

            if now > pledge.deadline:
                try:
                    await pledges_api.patch_pledge(pledge.id, PledgeStatusUpdate(status="failed"))
                    return {
                        "pledge_id": pledge.id,
                        "status": "failed",
                        "actual_value": actual_converted,
                        "target_value": pledge.target_value,
                        "reason": "goal_not_met_before_deadline",
                    }
                except Exception as e:
                    return {"pledge_id": pledge.id, "status": "error", "message": f"Failed to update status: {e}"}

            return {
                "pledge_id": pledge.id,
                "status": "pending",
                "actual_value": actual_converted,
                "target_value": pledge.target_value,
                "message": f"Progress: {actual_converted:.2f} / {pledge.target_value} {pledge.target_unit}",
            }

    except Exception as e:
        return {"pledge_id": pledge.id, "status": "error", "message": f"Unexpected error: {e}"}


async def _fetch_workouts(users_api, user_id: int, start: datetime, end: datetime) -> list:
    """Fetch all pages of workout data via the generated client."""
    workouts = []
    next_token = None
    max_pages = 10

    for _ in range(max_pages):
        response = await users_api.get_user_workouts(
            user_id=user_id,
            start=start,
            end=end,
            next_token=next_token,
        )
        if response.records:
            workouts.extend(response.records)

        next_token = getattr(response, "next_token", None)
        if not next_token:
            break

    return workouts
