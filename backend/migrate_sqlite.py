import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import URL, create_engine, func, inspect, select, text

from backend import models  # noqa: F401 - register ORM models in Base.metadata
from backend.database import Base, engine


def migrate(source_file):
    if engine.dialect.name != "postgresql":
        raise RuntimeError(
            "Destination must be PostgreSQL"
        )

    source_path = Path(source_file).resolve()

    if not source_path.is_file():
        raise FileNotFoundError(source_path)

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    backup = source_path.parent / (
        f"sqlite_backup_{timestamp}.db"
    )

    with sqlite3.connect(
        source_path.as_uri() + "?mode=ro",
        uri=True
    ) as source_db:

        with sqlite3.connect(backup) as backup_db:
            source_db.backup(backup_db)

            result = backup_db.execute(
                "PRAGMA integrity_check"
            ).fetchone()

            if result[0] != "ok":
                raise RuntimeError(
                    "SQLite integrity check failed"
                )

    print(f"SQLite backup created: {backup}")

    source_engine = create_engine(
        URL.create(
            "sqlite",
            database=str(backup)
        )
    )

    tables = Base.metadata.sorted_tables

    source_tables = set(
        inspect(source_engine).get_table_names()
    )

    expected_tables = {
        table.name for table in tables
    }

    if (
        source_tables - {"alembic_version"}
        != expected_tables
    ):
        raise RuntimeError(
            "SQLite schema differs from application models"
        )

    try:
        with source_engine.connect() as source:
            with engine.begin() as destination:

                for table in tables:
                    count = destination.execute(
                        select(func.count())
                        .select_from(table)
                    ).scalar_one()

                    if count:
                        raise RuntimeError(
                            f"Destination table {table.name} "
                            "is not empty"
                        )

                for table in tables:
                    copied = 0

                    result = source.execute(
                        select(table)
                    ).mappings()

                    for batch in result.partitions(500):
                        destination.execute(
                            table.insert(),
                            [dict(row) for row in batch]
                        )

                        copied += len(batch)

                    actual = destination.execute(
                        select(func.count())
                        .select_from(table)
                    ).scalar_one()

                    if copied != actual:
                        raise RuntimeError(
                            f"Count mismatch: {table.name}"
                        )

                    if "id" in table.c and copied:
                        maximum_id = destination.execute(
                            select(func.max(table.c.id))
                        ).scalar_one()

                        sequence = destination.execute(
                            text(
                                "SELECT pg_get_serial_sequence"
                                "(:table, :column)"
                            ),
                            {
                                "table": table.name,
                                "column": "id"
                            }
                        ).scalar_one()

                        if sequence:
                            destination.execute(
                                text(
                                    "SELECT setval("
                                    "CAST(:sequence AS regclass), "
                                    ":value, true)"
                                ),
                                {
                                    "sequence": sequence,
                                    "value": maximum_id
                                }
                            )

                    print(
                        f"{table.name}: {copied} records copied"
                    )

        print("Migration completed successfully")

    finally:
        source_engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python -m backend.migrate_sqlite "
            "<sqlite_file>"
        )

    migrate(sys.argv[1])