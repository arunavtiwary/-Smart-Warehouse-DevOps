import os
import time
from flask_migrate import stamp, upgrade
from sqlalchemy import inspect, text
from app import create_app, seed_initial_data
from app.extensions import db


def run_migrations_and_seed():
    app = create_app()
    with app.app_context():
        dialect = db.engine.dialect.name
        lock_conn = None

        # Retry briefly if database is still finishing startup
        for attempt in range(10):
            try:
                lock_conn = db.engine.connect()
                break
            except Exception:
                if attempt == 9:
                    raise
                time.sleep(2)

        try:
            if dialect == "mysql":
                lock_conn.execute(text("SELECT GET_LOCK('smart_warehouse_init', 60)"))

            inspector = inspect(db.engine)
            tables = set(inspector.get_table_names())
            if "user" in tables and "alembic_version" not in tables:
                # Existing live database created before Flask-Migrate: stamp baseline
                stamp(revision="0001_initial")

            upgrade()
            seed_initial_data()
        finally:
            if dialect == "mysql" and lock_conn is not None:
                try:
                    lock_conn.execute(text("SELECT RELEASE_LOCK('smart_warehouse_init')"))
                except Exception:
                    pass
            if lock_conn is not None:
                lock_conn.close()


if __name__ == "__main__":
    run_migrations_and_seed()
    os.execvp(
        "gunicorn",
        ["gunicorn", "--workers", "1", "--threads", "4", "--bind", "0.0.0.0:5000", "run:app"],
    )
