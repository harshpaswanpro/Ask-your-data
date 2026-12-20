"""Build the SQLite database from the raw CSV."""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_CSV = "data/insurance_claims.csv"
DEFAULT_DB = "data/claims.db"


def build_db(csv_path=DEFAULT_CSV, db_path=DEFAULT_DB):
    df = pd.read_csv(csv_path)
    df = df.loc[:, ~df.columns.str.startswith("_c")]
    df.columns = [c.replace("-", "_") for c in df.columns]
    df = df.replace("?", "Unknown")
    df["authorities_contacted"] = df["authorities_contacted"].fillna("None")
    for c in ["insured_sex", "property_damage", "police_report_available"]:
        df[c] = df[c].str.title()

    df["fraud_flag"] = (df.pop("fraud_reported") == "Y").astype(int)
    df["fraud_status"] = np.where(df.fraud_flag == 1, "Fraud", "Legitimate")
    df.insert(0, "claim_id", range(1, len(df) + 1))

    # derived columns that make business questions easy to ask
    df["age_group"] = pd.cut(df.age, [0, 29, 39, 49, 59, 200],
                             labels=["18-29", "30-39", "40-49", "50-59", "60+"]).astype(str)
    df["time_of_day"] = pd.cut(df.incident_hour_of_the_day, [-1, 5, 11, 17, 23],
                               labels=["Night (0-5)", "Morning (6-11)", "Afternoon (12-17)",
                                       "Evening (18-23)"]).astype(str)
    dt = pd.to_datetime(df.incident_date)
    df["incident_month"] = dt.dt.strftime("%Y-%m")
    df["incident_weekday"] = dt.dt.day_name()
    df["weekday_num"] = dt.dt.dayofweek

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as con:
        df.to_sql("claims", con, if_exists="replace", index=False)
    return len(df)


def schema_text(db_path=DEFAULT_DB, max_values=12):
    """Human/LLM-readable description of the table: columns, types, sample categories."""
    with sqlite3.connect(db_path) as con:
        info = con.execute("PRAGMA table_info(claims)").fetchall()
        lines = ["Table claims (one row per insurance claim):"]
        for _, name, typ, *_ in info:
            line = f"  {name} {typ}"
            if typ == "TEXT":
                vals = [r[0] for r in con.execute(f"SELECT DISTINCT {name} FROM claims LIMIT {max_values + 1}")]
                if len(vals) <= max_values:
                    line += "  -- values: " + ", ".join(map(str, vals))
            lines.append(line)
    return "\n".join(lines)


if __name__ == "__main__":
    print(f"Built {DEFAULT_DB} with {build_db():,} claims")
