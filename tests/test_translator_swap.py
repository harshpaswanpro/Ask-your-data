"""Proves the parser is swappable and that the guard protects against a bad LLM completion."""
from src.engine import Engine
from src.translator import Translation


class FakeLLM:
    name = "fake-llm"
    def __init__(self, sql): self.sql = sql
    def translate(self, question): return Translation(self.sql, [], "fake LLM output", [])


def test_swapped_in_translator_runs_through_same_engine(engine):
    e = Engine(db_path=engine.db_path, translator=FakeLLM(
        "SELECT incident_state, COUNT(*) AS claims FROM claims GROUP BY incident_state ORDER BY claims DESC"))
    a = e.ask("anything")
    assert a.ok and len(a.df) == 7


def test_malicious_llm_output_is_blocked(engine):
    for bad in ["DROP TABLE claims", "SELECT 1; DELETE FROM claims", "UPDATE claims SET fraud_flag=0"]:
        a = Engine(db_path=engine.db_path, translator=FakeLLM(bad)).ask("anything")
        assert not a.ok and "safety guard" in a.message
    assert engine.con.execute("SELECT COUNT(*) FROM claims").fetchone()[0] == 1000
