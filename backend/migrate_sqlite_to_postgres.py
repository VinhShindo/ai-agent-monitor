"""
Migrate all data from SQLite to PostgreSQL while preserving primary keys.

Usage:
    python migrate_sqlite_to_postgres.py \
        --sqlite-url sqlite:///./student_advisor.db \
        --postgres-url postgresql+psycopg2://postgres:postgres@localhost:5432/student_advisor

If --postgres-url is omitted, DATABASE_URL from app.config is used.
"""

from __future__ import annotations

import argparse
import hashlib
from collections import defaultdict, deque
from typing import Dict, Iterable, List, Sequence

from sqlalchemy import MetaData, Table, String, create_engine, func, insert, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql import Select

from app.config import settings
from app.database import Base

import app.models  # noqa: F401 - ensure ORM models are registered


EXCLUDED_TABLES = {"sqlite_sequence"}


def chunked_mappings(result, size: int):
    while True:
        rows = result.fetchmany(size)
        if not rows:
            break
        yield [dict(row._mapping) for row in rows]


def get_transfer_tables(source_engine: Engine, target_engine: Engine) -> List[str]:
    src_meta = MetaData()
    tgt_meta = MetaData()
    src_meta.reflect(bind=source_engine)
    tgt_meta.reflect(bind=target_engine)

    source_tables = set(src_meta.tables.keys()) - EXCLUDED_TABLES
    target_tables = set(tgt_meta.tables.keys()) - EXCLUDED_TABLES

    common = sorted(source_tables & target_tables)
    if not common:
        raise RuntimeError("No common tables found between SQLite and PostgreSQL")

    skipped = sorted(source_tables - target_tables)
    if skipped:
        print(f"[WARN] Skipping tables not found in PostgreSQL schema: {', '.join(skipped)}")

    return common


def topological_table_order(target_engine: Engine, table_names: Sequence[str]) -> List[str]:
    meta = MetaData()
    meta.reflect(bind=target_engine, only=list(table_names))

    dependencies: Dict[str, set] = {name: set() for name in table_names}
    reverse_graph: Dict[str, set] = defaultdict(set)

    for table in meta.tables.values():
        for fk in table.foreign_keys:
            ref_table = fk.column.table.name
            if ref_table in dependencies and ref_table != table.name:
                dependencies[table.name].add(ref_table)
                reverse_graph[ref_table].add(table.name)

    queue = deque(sorted([name for name, deps in dependencies.items() if not deps]))
    ordered: List[str] = []

    while queue:
        table = queue.popleft()
        ordered.append(table)
        for dependent in sorted(reverse_graph.get(table, [])):
            dependencies[dependent].discard(table)
            if not dependencies[dependent]:
                queue.append(dependent)

    if len(ordered) != len(table_names):
        remaining = sorted(set(table_names) - set(ordered))
        print(
            "[WARN] Foreign key cycle detected. Appending remaining tables in stable order: "
            + ", ".join(remaining)
        )
        ordered.extend(remaining)

    return ordered


def truncate_tables(target_engine: Engine, table_order: Iterable[str]) -> None:
    with target_engine.begin() as conn:
        for table in reversed(list(table_order)):
            conn.execute(text(f'TRUNCATE TABLE "{table}" RESTART IDENTITY CASCADE'))


def _quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _build_fk_sql(definition: dict, not_valid: bool = True) -> str:
    table_name = _quote_identifier(definition["table_name"])
    constraint_name = _quote_identifier(definition["name"])
    constrained = ", ".join(_quote_identifier(col) for col in definition["constrained_columns"])
    referred_table = _quote_identifier(definition["referred_table"])
    referred = ", ".join(_quote_identifier(col) for col in definition["referred_columns"])

    sql = (
        f"ALTER TABLE {table_name} ADD CONSTRAINT {constraint_name} "
        f"FOREIGN KEY ({constrained}) REFERENCES {referred_table} ({referred})"
    )

    options = definition.get("options") or {}
    ondelete = options.get("ondelete")
    onupdate = options.get("onupdate")

    if ondelete:
        sql += f" ON DELETE {ondelete}"
    if onupdate:
        sql += f" ON UPDATE {onupdate}"
    if not_valid:
        sql += " NOT VALID"

    return sql


def _make_fk_name(table_name: str, constrained_columns: Sequence[str], referred_table: str) -> str:
    raw = f"{table_name}:{','.join(constrained_columns)}->{referred_table}"
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()[:8]
    return f"fk_{table_name}_{digest}"


def collect_foreign_keys(table_names: Sequence[str]) -> List[dict]:
    fk_defs: List[dict] = []

    for table_name in table_names:
        table = Base.metadata.tables.get(table_name)
        if table is None:
            continue

        for fk in table.foreign_key_constraints:
            constrained_columns = [col.name for col in fk.columns]
            referred_table = fk.referred_table.name if fk.referred_table is not None else None
            referred_columns = [elem.column.name for elem in fk.elements]
            if not constrained_columns or not referred_columns or not referred_table:
                continue

            fk_name = fk.name or _make_fk_name(table_name, constrained_columns, referred_table)

            first_elem = next(iter(fk.elements), None)
            options = {}
            if first_elem is not None:
                if first_elem.ondelete:
                    options["ondelete"] = first_elem.ondelete
                if first_elem.onupdate:
                    options["onupdate"] = first_elem.onupdate

            fk_defs.append(
                {
                    "table_name": table_name,
                    "name": fk_name,
                    "constrained_columns": constrained_columns,
                    "referred_table": referred_table,
                    "referred_columns": referred_columns,
                    "options": options,
                }
            )

    return fk_defs


def widen_varchar_columns_for_source(
    source_engine: Engine,
    target_engine: Engine,
    table_names: Sequence[str],
) -> None:
    source_meta = MetaData()
    target_meta = MetaData()
    source_meta.reflect(bind=source_engine, only=list(table_names))
    target_meta.reflect(bind=target_engine, only=list(table_names))

    widened = 0
    with target_engine.begin() as tgt_conn:
        with source_engine.connect() as src_conn:
            for table_name in table_names:
                if table_name not in source_meta.tables or table_name not in target_meta.tables:
                    continue

                source_table = source_meta.tables[table_name]
                target_table = target_meta.tables[table_name]

                for target_col in target_table.columns:
                    if target_col.name not in source_table.columns:
                        continue

                    if not isinstance(target_col.type, String) or not target_col.type.length:
                        continue

                    source_col = source_table.c[target_col.name]
                    max_len = src_conn.execute(
                        select(func.max(func.length(source_col)))
                    ).scalar()
                    if max_len is None:
                        continue

                    if int(max_len) > int(target_col.type.length):
                        table_ident = _quote_identifier(table_name)
                        col_ident = _quote_identifier(target_col.name)
                        tgt_conn.execute(
                            text(f"ALTER TABLE {table_ident} ALTER COLUMN {col_ident} TYPE TEXT")
                        )
                        widened += 1
                        print(
                            f"[WIDEN] {table_name}.{target_col.name}: VARCHAR({target_col.type.length}) -> TEXT "
                            f"(source max length = {max_len})"
                        )

    if widened:
        print(f"[STEP] Widened {widened} VARCHAR columns to TEXT for data compatibility")


def drop_foreign_keys(target_engine: Engine, fk_defs: Sequence[dict]) -> None:
    with target_engine.begin() as conn:
        for fk in fk_defs:
            table_name = _quote_identifier(fk["table_name"])
            constraint_name = _quote_identifier(fk["name"])
            conn.execute(text(f"ALTER TABLE {table_name} DROP CONSTRAINT IF EXISTS {constraint_name}"))


def recreate_foreign_keys_not_valid(target_engine: Engine, fk_defs: Sequence[dict]) -> None:
    with target_engine.begin() as conn:
        for fk in fk_defs:
            conn.execute(text(_build_fk_sql(fk, not_valid=True)))


def copy_table_data(
    source_engine: Engine,
    target_engine: Engine,
    table_name: str,
    batch_size: int,
) -> int:
    source_meta = MetaData()
    target_meta = MetaData()
    source_table = Table(table_name, source_meta, autoload_with=source_engine)
    target_table = Table(table_name, target_meta, autoload_with=target_engine)

    source_columns = {column.name for column in source_table.columns}
    ordered_columns = [col.name for col in target_table.columns if col.name in source_columns]
    if not ordered_columns:
        return 0

    stmt: Select = select(*[source_table.c[col] for col in ordered_columns])
    total = 0

    with source_engine.connect() as src_conn, target_engine.begin() as tgt_conn:
        result = src_conn.execute(stmt)
        for batch in chunked_mappings(result, batch_size):
            tgt_conn.execute(insert(target_table), batch)
            total += len(batch)

    return total


def reset_postgres_sequences(target_engine: Engine, table_names: Sequence[str]) -> None:
    with target_engine.begin() as conn:
        for table_name in table_names:
            table = Table(table_name, MetaData(), autoload_with=target_engine)
            for column in table.columns:
                if not column.primary_key:
                    continue
                seq_name = conn.execute(
                    text("SELECT pg_get_serial_sequence(:table_name, :column_name)"),
                    {
                        "table_name": table_name,
                        "column_name": column.name,
                    },
                ).scalar()
                if not seq_name:
                    continue

                max_id = conn.execute(select(func.max(column))).scalar()
                if max_id is None:
                    conn.execute(text("SELECT setval(:seq, 1, false)"), {"seq": seq_name})
                else:
                    conn.execute(text("SELECT setval(:seq, :value, true)"), {"seq": seq_name, "value": max_id})


def count_rows(engine: Engine, table_name: str) -> int:
    table = Table(table_name, MetaData(), autoload_with=engine)
    with engine.connect() as conn:
        return conn.execute(select(func.count()).select_from(table)).scalar_one()


def validate_counts(source_engine: Engine, target_engine: Engine, tables: Sequence[str]) -> bool:
    ok = True
    for table in tables:
        src_count = count_rows(source_engine, table)
        tgt_count = count_rows(target_engine, table)
        status = "OK" if src_count == tgt_count else "MISMATCH"
        print(f"[CHECK] {table}: sqlite={src_count}, postgres={tgt_count} -> {status}")
        if src_count != tgt_count:
            ok = False
    return ok


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Migrate data from SQLite to PostgreSQL")
    parser.add_argument(
        "--sqlite-url",
        default="sqlite:///./student_advisor.db",
        help="SQLite database URL",
    )
    parser.add_argument(
        "--postgres-url",
        default=settings.DATABASE_URL,
        help="PostgreSQL database URL (defaults to app config DATABASE_URL)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=2000,
        help="Rows per insert batch",
    )
    parser.add_argument(
        "--no-truncate",
        action="store_true",
        help="Do not truncate PostgreSQL tables before import",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.sqlite_url.startswith("sqlite"):
        raise ValueError("--sqlite-url must be a SQLite URL")
    if "postgresql" not in args.postgres_url:
        raise ValueError("--postgres-url must be a PostgreSQL URL")

    source_engine = create_engine(args.sqlite_url)
    target_engine = create_engine(args.postgres_url, pool_pre_ping=True)

    try:
        print("[STEP] Ensuring PostgreSQL schema exists from ORM models...")
        Base.metadata.create_all(bind=target_engine)

        tables = get_transfer_tables(source_engine, target_engine)
        ordered_tables = topological_table_order(target_engine, tables)

        print("[STEP] Checking VARCHAR columns against SQLite data...")
        widen_varchar_columns_for_source(source_engine, target_engine, ordered_tables)

        fk_defs = collect_foreign_keys(ordered_tables)
        if fk_defs:
            print(f"[STEP] Temporarily dropping {len(fk_defs)} foreign keys for SQLite-compatible import...")
            drop_foreign_keys(target_engine, fk_defs)

        if not args.no_truncate:
            print("[STEP] Truncating PostgreSQL tables...")
            truncate_tables(target_engine, ordered_tables)

        print(f"[STEP] Copying {len(ordered_tables)} tables...")
        copied_total = 0
        for table_name in ordered_tables:
            inserted = copy_table_data(
                source_engine=source_engine,
                target_engine=target_engine,
                table_name=table_name,
                batch_size=args.batch_size,
            )
            copied_total += inserted
            print(f"[COPY] {table_name}: inserted {inserted} rows")

        print("[STEP] Resetting PostgreSQL sequences...")
        reset_postgres_sequences(target_engine, ordered_tables)

        if fk_defs:
            print("[STEP] Recreating foreign keys as NOT VALID to preserve legacy SQLite data...")
            recreate_foreign_keys_not_valid(target_engine, fk_defs)

        print("[STEP] Validating row counts...")
        valid = validate_counts(source_engine, target_engine, ordered_tables)
        if not valid:
            print("[FAIL] Validation mismatch found. Please review [CHECK] output.")
            return 2

        print(f"[DONE] Migration completed successfully. Total rows inserted: {copied_total}")
        return 0

    except SQLAlchemyError as exc:
        print(f"[ERROR] Migration failed due to SQLAlchemy error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
