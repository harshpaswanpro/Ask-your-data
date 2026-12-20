"""The swap point: anything that can turn a question into SQL implements `translate`.

RuleBasedTranslator  - the default, deterministic parser (src/parser.py)
LLMTranslator        - optional, in src/llm_translator.py
The engine runs the SAME safety guard on the output of either one.
"""
import sqlite3
from dataclasses import dataclass, field
from . import metadata as md
from .parser import RuleBasedParser, Unsupported
from .sql_builder import build_sql, describe


@dataclass
class Translation:
    sql: str
    params: list = field(default_factory=list)
    interpretation: str = ""
    notes: list = field(default_factory=list)


class RuleBasedTranslator:
    name = "rule-based"

    def __init__(self, db_path):
        with sqlite3.connect(db_path) as con:
            values = {c: [r[0] for r in con.execute(f"SELECT DISTINCT {c} FROM claims")] for c in md.FILTER_COLS}
        self.parser = RuleBasedParser(values)

    def translate(self, question):
        intent = self.parser.parse(question)
        sql, params, notes = build_sql(intent)
        return Translation(sql, params, describe(intent), notes)
