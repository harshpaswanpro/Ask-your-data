"""Run the 7 showcase business questions and save charts + a results report.   python demo.py"""
import json
from pathlib import Path
from src.engine import Engine

QUESTIONS = [
    "What is the fraud rate by incident severity?",
    "How many claims were filed in each state?",
    "What is the average claim amount by incident type?",
    "Show the top 5 hobbies by fraud rate",
    "What is the average annual premium by age group?",
    "What is the total claim amount of fraudulent claims in Ohio?",
    "How many major damage claims are over 60000?",
]


def md_table(df):
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "\n".join("| " + " | ".join(f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
                                              for v in row) + " |" for row in df.itertuples(index=False))


def main():
    eng = Engine()
    out = Path("outputs"); (out / "charts").mkdir(parents=True, exist_ok=True)
    results, lines = [], ["# Demo results\n"]
    for i, q in enumerate(QUESTIONS, 1):
        a = eng.ask(q, chart_dir=out / "charts")
        assert a.ok, a.message
        chart = Path(a.chart_path).as_posix() if a.chart_path else None
        results.append({"n": i, "question": q, "interpretation": a.interpretation, "sql": a.sql_display,
                        "notes": a.notes, "table_md": md_table(a.df), "chart": chart})
        lines += [f"## {i}. {q}", f"*{a.interpretation}*\n", "```sql", a.sql_display, "```", md_table(a.df), ""]
        if chart:
            lines.append(f"![chart]({Path(chart).relative_to('outputs').as_posix()})\n")
        print(f"[{i}] {q}  ->  {len(a.df)} row(s)" + (f", chart {chart}" if chart else ""))
    (out / "demo_results.md").write_text("\n".join(lines))
    (out / "demo_results.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
