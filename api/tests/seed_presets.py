"""Helper to seed evaluation presets into a test database."""
from pathlib import Path


def seed_evaluation_presets(engine):
    """Execute the preset INSERT from the migration file."""
    migration_file = Path(__file__).parent.parent / "atlas" / "migrations" / "202509271937_init.sql"
    with open(migration_file, "r") as f:
        sql = f.read()

    # Extract just the INSERT INTO evaluation_presets statement
    start = sql.find("INSERT INTO evaluation_presets")
    if start == -1:
        raise RuntimeError("Could not find evaluation_presets INSERT in migration")
    end = sql.find("ON CONFLICT (id) DO NOTHING;", start)
    if end == -1:
        raise RuntimeError("Could not find end of evaluation_presets INSERT")
    insert_sql = sql[start:end + len("ON CONFLICT (id) DO NOTHING;")]

    raw_conn = engine.raw_connection()
    try:
        cursor = raw_conn.cursor()
        cursor.execute(insert_sql)
        raw_conn.commit()
    finally:
        raw_conn.close()
