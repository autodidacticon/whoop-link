from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional

from sqlmodel import Session, select
from sqlmodel import create_engine

from db.models import User, Pledge, PledgeEvaluation, PledgeStatus


DEFAULT_DB_URL = "postgresql+psycopg://wp_user:wp_password@localhost:5432/wellness_pledge"


def parse_dt(value: str) -> datetime:
    # Accept Z suffix
    if value.endswith("Z"):
        value = value.replace("Z", "+00:00")
    return datetime.fromisoformat(value)


def get_engine() -> Any:
    db_url = os.getenv("DATABASE_URL", DEFAULT_DB_URL)
    return create_engine(db_url, pool_pre_ping=True)


def upsert_user(session: Session, data: Dict[str, Any]) -> User:
    email = data["email"].lower()
    username = data["username"]

    stmt = select(User).where(User.email == email)
    user = session.exec(stmt).first()
    if user is None:
        user = User(
            username=username,
            email=email,
            whoop_connected=bool(data.get("whoop_connected", False)),
            whoop_user_id=data.get("whoop_user_id"),
        )
        session.add(user)
        session.flush()
    else:
        # Update select fields
        user.username = username
        user.whoop_connected = bool(data.get("whoop_connected", user.whoop_connected))
        user.whoop_user_id = data.get("whoop_user_id", user.whoop_user_id)
    return user


def natural_pledge_key(user_id: int, task: str, deadline: datetime) -> tuple[int, str, datetime]:
    return (user_id, task.strip(), deadline)


def upsert_pledge(session: Session, user: User, data: Dict[str, Any]) -> Pledge:
    task: str = data["task"].strip()
    deadline = parse_dt(data["deadline"]) if isinstance(data["deadline"], str) else data["deadline"]

    # Find by natural key
    stmt = select(Pledge).where(
        (Pledge.user_id == user.id),
        (Pledge.task == task),
        (Pledge.deadline == deadline),
    )
    pledge = session.exec(stmt).first()

    amount = Decimal(str(data["amount"]))
    status = PledgeStatus(data.get("status", PledgeStatus.active))
    eval_crit = str(data["evaluation_criterion"])
    target_value = float(data.get("target_value", 5.0))
    target_unit = str(data.get("target_unit", "units"))

    if pledge is None:
        pledge = Pledge(
            user_id=user.id,
            amount=amount,
            task=task,
            target_value=target_value,
            target_unit=target_unit,
            deadline=deadline,
            status=status,
            evaluation_criterion=eval_crit,
        )
        session.add(pledge)
        session.flush()
    else:
        pledge.amount = amount
        pledge.status = status
        pledge.evaluation_criterion = eval_crit
        pledge.target_value = target_value
        pledge.target_unit = target_unit
    return pledge


def ensure_evaluation(
    session: Session, pledge: Pledge, data: Dict[str, Any]
) -> PledgeEvaluation:
    evaluated_at = parse_dt(data["evaluated_at"]) if isinstance(data.get("evaluated_at"), str) else data.get("evaluated_at")
    completed = bool(data["completed"])  # required
    actual_value = data.get("actual_value")
    actual_unit = data.get("actual_unit")
    notes = data.get("notes")
    snapshot = data.get("data_snapshot")

    # Try to find an identical evaluation to keep idempotent behavior
    stmt = select(PledgeEvaluation).where(
        (PledgeEvaluation.pledge_id == pledge.id),
        (PledgeEvaluation.evaluated_at == evaluated_at),
        (PledgeEvaluation.completed == completed),
        (PledgeEvaluation.notes == notes),
    )
    existing = session.exec(stmt).first()
    if existing:
        return existing

    ev = PledgeEvaluation(
        pledge_id=pledge.id,
        evaluated_at=evaluated_at or datetime.now(timezone.utc),
        completed=completed,
        actual_value=actual_value,
        actual_unit=actual_unit,
        notes=notes,
        data_snapshot=snapshot,
    )
    session.add(ev)
    return ev


def load_demo_json(path: Optional[str] = None) -> Dict[str, Any]:
    if path is None:
        # Resolve relative to this file
        here = Path(__file__).resolve().parent
        path = str(here / "demo_data.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_from_data(data: Dict[str, Any]) -> dict:
    engine = get_engine()
    created = {"users": 0, "pledges": 0, "evaluations": 0}
    updated = {"users": 0, "pledges": 0}

    with Session(engine) as session:
        for u in data.get("users", []):
            user_before = session.exec(select(User).where(User.email == u["email"].lower())).first()
            user = upsert_user(session, u)
            if user_before is None:
                created["users"] += 1
            else:
                updated["users"] += 1

            for p in u.get("pledges", []):
                # Determine if pledge existed
                deadline = parse_dt(p["deadline"]) if isinstance(p["deadline"], str) else p["deadline"]
                existing = session.exec(
                    select(Pledge).where(
                        (Pledge.user_id == user.id),
                        (Pledge.task == p["task"].strip()),
                        (Pledge.deadline == deadline),
                    )
                ).first()
                pledge = upsert_pledge(session, user, p)
                if existing is None:
                    created["pledges"] += 1
                else:
                    updated["pledges"] += 1

                for ev in p.get("evaluations", []):
                    _ = ensure_evaluation(session, pledge, ev)
                    created["evaluations"] += 1  # approximate; could check duplicates

        session.commit()

    return {"created": created, "updated": updated}


def main() -> None:
    data_path = os.getenv("SEED_DATA_PATH")
    data = load_demo_json(data_path)
    result = seed_from_data(data)
    print("Seed completed:", json.dumps(result))


if __name__ == "__main__":
    main()
