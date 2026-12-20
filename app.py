"""Command-line interface.

    python app.py                      interactive session
    python app.py "fraud rate by severity"
    python app.py --llm "..."          use the optional LLM translator
"""
import argparse
from src.engine import Engine, HELP


def show(a):
    print()
    if not a.ok:
        print(a.message); return
    print(f"Interpretation: {a.interpretation}")
    for n in a.notes:
        print(f"Note: {n}")
    print(f"\nSQL:\n{a.sql_display}\n")
    print(a.df.to_string(index=False) if len(a.df) else "(no rows)")
    if a.chart_path:
        print(f"\nChart saved: {a.chart_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="*")
    ap.add_argument("--llm", action="store_true", help="use the LLM translator (needs ANTHROPIC_API_KEY)")
    ap.add_argument("--chart-dir", default="outputs/charts/session")
    args = ap.parse_args()

    translator = None
    if args.llm:
        from src.llm_translator import LLMTranslator
        from src.db import DEFAULT_DB
        translator = LLMTranslator(DEFAULT_DB)
    eng = Engine(translator=translator)

    if args.question:
        show(eng.ask(" ".join(args.question), args.chart_dir)); return
    print("Ask-Your-Data  (type 'help' for examples, 'quit' to exit)")
    while True:
        try:
            q = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"quit", "exit", "q"}:
            break
        if q.lower() == "help":
            print(HELP); continue
        if q:
            show(eng.ask(q, args.chart_dir))


if __name__ == "__main__":
    main()
