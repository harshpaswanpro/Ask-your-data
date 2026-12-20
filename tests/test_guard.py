import pytest
from src.guard import GuardError, validate_select_only, run_select


@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM claims",
    "SELECT incident_type, AVG(total_claim_amount) FROM claims WHERE incident_state = 'OH' GROUP BY 1;",
    "WITH t AS (SELECT * FROM claims) SELECT COUNT(*) FROM t",
    "SELECT COUNT(*) FROM claims WHERE incident_type = 'Delete; DROP TABLE claims'",   # keywords inside a string literal
])
def test_allows_safe_selects(sql):
    assert validate_select_only(sql)


@pytest.mark.parametrize("sql", [
    "DROP TABLE claims",
    "DELETE FROM claims",
    "UPDATE claims SET fraud_flag = 0",
    "INSERT INTO claims (claim_id) VALUES (1)",
    "SELECT 1; DROP TABLE claims",
    "SELECT * FROM claims -- hide",
    "SELECT * FROM claims /* x */",
    "PRAGMA table_info(claims)",
    "ATTACH DATABASE 'x.db' AS x",
    "SELECT * FROM sqlite_master",
    "SELECT * FROM claims JOIN other_table ON 1=1",
    "",
])
def test_blocks_unsafe_sql(sql):
    with pytest.raises(GuardError):
        validate_select_only(sql)


def test_database_is_read_only_even_if_guard_were_bypassed(engine):
    """Layers 2+3: bypass the text guard and talk to the connection directly."""
    for stmt in ["DELETE FROM claims", "DROP TABLE claims", "UPDATE claims SET fraud_flag = 0"]:
        with pytest.raises(Exception):
            engine.con.execute(stmt)
    assert engine.con.execute("SELECT COUNT(*) FROM claims").fetchone()[0] == 1000
