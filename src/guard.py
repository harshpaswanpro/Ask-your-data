"""Safety layers that make destructive SQL impossible.

Layer 1  guard.validate_select_only()  - text checks (single SELECT, no write keywords, claims table only)
Layer 2  connect_readonly()            - SQLite opened in read-only mode + PRAGMA query_only
Layer 3  authorizer                    - SQLite itself refuses anything except SELECT / column reads / functions
"""
import re
import sqlite3
from pathlib import Path
import pandas as pd

ALLOWED_TABLES = {"claims"}
FORBIDDEN = {"insert", "update", "delete", "drop", "alter", "create", "truncate", "attach", "detach",
             "pragma", "vacuum", "reindex", "analyze", "begin", "commit", "rollback", "savepoint",
             "release", "load_extension"}


class GuardError(Exception):
    """Raised when SQL is not a safe, read-only query on the claims table."""


def _strip_literals(sql):
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)
    return re.sub(r'"(?:[^"]|"")*"', '""', sql)


def validate_select_only(sql):
    if not sql or not sql.strip():
        raise GuardError("Empty query.")
    body = _strip_literals(sql.strip())
    if "--" in body or "/*" in body or "*/" in body:
        raise GuardError("SQL comments are not allowed.")
    stmt = body.rstrip().rstrip(";")
    if ";" in stmt:
        raise GuardError("Multiple statements are not allowed.")
    first = re.match(r"\s*([a-zA-Z_]+)", stmt)
    if not first or first.group(1).lower() not in {"select", "with"}:
        raise GuardError("Only SELECT queries are allowed.")
    bad = set(re.findall(r"[a-z_]+", stmt.lower())) & FORBIDDEN
    if bad:
        raise GuardError(f"Forbidden keyword(s): {', '.join(sorted(bad))}.")
    low = stmt.lower()
    ctes = set(re.findall(r"\bwith\s+(?:recursive\s+)?([a-z_][a-z0-9_]*)\s+as\s*\(", low)) | \
           set(re.findall(r",\s*([a-z_][a-z0-9_]*)\s+as\s*\(", low))
    tables = set(re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)", low)) - ctes
    if tables - ALLOWED_TABLES:
        raise GuardError(f"Table(s) not allowed: {', '.join(sorted(tables - ALLOWED_TABLES))}.")
    return sql.strip()


_OK_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def _authorizer(action, *_):
    return sqlite3.SQLITE_OK if action in _OK_ACTIONS else sqlite3.SQLITE_DENY


def connect_readonly(db_path):
    con = sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True)
    con.execute("PRAGMA query_only = ON")
    con.set_authorizer(_authorizer)
    return con


def run_select(con, sql, params=(), max_rows=1000):
    """Validate, then execute. Returns a DataFrame."""
    validate_select_only(sql)
    try:
        cur = con.execute(sql, list(params))
    except sqlite3.Error as e:
        raise GuardError(f"Query rejected by database: {e}") from e
    cols = [d[0] for d in cur.description]
    return pd.DataFrame(cur.fetchmany(max_rows), columns=cols)
