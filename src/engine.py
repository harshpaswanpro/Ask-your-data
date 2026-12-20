"""Ask a question, get an answer: translate -> guard -> execute (read-only) -> chart."""
from dataclasses import dataclass, field
from pathlib import Path
import pandas as pd

from .db import build_db, DEFAULT_DB, DEFAULT_CSV
from .guard import GuardError, connect_readonly, run_select
from .parser import Refused, Unsupported
from .sql_builder import sql_for_display
from .translator import RuleBasedTranslator
from .charts import auto_chart, slugify

HELP = """I can answer questions about claims, fraud, claim amounts and premiums. Try:
  - What is the fraud rate by incident severity?
  - How many claims were filed in each state?
  - What is the average claim amount by incident type?
  - Show the top 5 hobbies by fraud rate
  - What is the total claim amount of fraudulent claims in Ohio?
  - How many major damage claims are over 60000?
Group by: severity, incident type, state, city, gender, education, occupation, hobby, car make/model,
age group, time of day, month, weekday, authorities, deductible, policy limit, fraud status ..."""


@dataclass
class Answer:
    question: str
    ok: bool = True
    interpretation: str = ""
    sql: str = ""
    params: list = field(default_factory=list)
    sql_display: str = ""
    df: pd.DataFrame = None
    chart_path: str = None
    notes: list = field(default_factory=list)
    message: str = ""            # error / refusal text


class Engine:
    def __init__(self, db_path=DEFAULT_DB, csv_path=DEFAULT_CSV, translator=None):
        if not Path(db_path).exists():
            build_db(csv_path, db_path)
        self.db_path = db_path
        self.con = connect_readonly(db_path)            # read-only for the whole session
        self.translator = translator or RuleBasedTranslator(db_path)

    def ask(self, question, chart_dir=None):
        a = Answer(question)
        try:
            tr = self.translator.translate(question)
            a.interpretation, a.sql, a.params, a.notes = tr.interpretation, tr.sql, tr.params, tr.notes
            a.sql_display = sql_for_display(tr.sql, tr.params)
            a.df = run_select(self.con, tr.sql, tr.params)          # guard runs here, for every translator
        except Refused as e:
            a.ok, a.message = False, f"Refused: {e}"
        except Unsupported as e:
            a.ok, a.message = False, f"{e}\n\n{HELP}"
        except GuardError as e:
            a.ok, a.message = False, f"Blocked by safety guard: {e}"
        else:
            if chart_dir:
                Path(chart_dir).mkdir(parents=True, exist_ok=True)
                a.chart_path = auto_chart(a.df, a.interpretation, Path(chart_dir) / f"{slugify(question)}.png")
        return a
