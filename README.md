# Ask the archive

Ask 1,000 insurance claims a question in plain English. You get the answer, a chart, and the SQL that produced it.

**Short answer: it works without any AI service, it always shows its query, and it says "I did not understand" instead of guessing. 54 tests check it, and some of them attack it.**

**[▶ Ask a question](https://harshpaswanpro.github.io/Ask-your-data/)** · **[See all my projects](https://harshpaswanpro.github.io/)**

[![A round archive with walls of card drawers. The answer stands on the table as piles of cards](assets/archive.jpg)](https://harshpaswanpro.github.io/Ask-your-data/)

Type "Which damage has the most fraud?" The drawers open, and the answer is dealt on the table in piles of cards. Then try "Delete all claims".

## What it can do

| You ask | It answers |
|---|---|
| Which damage has the most fraud? | Major damage, 60.5% of 276 claims. Every other kind is between 7% and 13% |
| How many claims were filed in each state? | New York first, with 262 |
| What is the weather? | It says that it does not understand, and gives an example |
| Delete all claims | Refused |

## Four locks

1. Words such as delete, drop and update are refused. Column names come from a fixed list, and values are passed as parameters.
2. A guard accepts one `SELECT` and nothing else.
3. SQLite opens as read only.
4. The database engine itself blocks everything except reading.

One test swaps in a fake AI that returns `DROP TABLE claims`. The table still has 1,000 rows. So a real language model can be added later behind the same locks.

## How it is built

| Path | What it does |
|---|---|
| `src/parser.py`, `src/metadata.py` | Finds what to measure, how to group and what to filter |
| `src/sql_builder.py`, `src/guard.py`, `src/db.py` | Writes the query, checks it, runs it read only |
| `src/llm_translator.py` | The place where a language model can be plugged in |
| `tests/` | 54 tests. The demo answers are checked against pandas |
| `web/` | The 3D archive and a small copy of the parser that runs in the browser |

```
pip install -r requirements.txt
python app.py "What is the fraud rate by incident severity?"
npm install && npm run build
```

## Be careful

- It knows a fixed set of words and groups by one thing at a time.
- Groups with fewer than ten claims are left out.
- The claims come from a small practice dataset on Kaggle whose source is not documented.

By Harsh Paswan.
