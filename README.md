[README.md](https://github.com/user-attachments/files/36614887/README.md)
<h1 align="center">💬 Ask-Your-Data</h1>
<h3 align="center">Natural-language analytics on insurance claims — plain English in, SQL, tables and charts out</h3>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-read--only-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/pandas-analysis-150458?logo=pandas&logoColor=white" alt="pandas">
  <img src="https://img.shields.io/badge/tests-54%20passing-brightgreen" alt="tests">
  <img src="https://img.shields.io/badge/LLM--ready-swappable%20parser-8A2BE2" alt="LLM ready">
</p>

---

## 📌 Table of Contents
1. [Overview](#-overview)
2. [Highlights](#-highlights)
3. [Project Structure](#-project-structure)
4. [Architecture](#-architecture)
5. [What You Can Ask](#-what-you-can-ask)
6. [Demo: 7 Business Questions](#-demo-7-business-questions)
7. [Safety by Design](#-safety-by-design)
8. [Testing](#-testing)
9. [Swapping in an LLM](#-swapping-in-an-llm-agentic-ai-extension)
10. [How to Run](#-how-to-run)
11. [Limitations & Next Steps](#-limitations--next-steps)

---

## 🔎 Overview
Business users rarely write SQL. **Ask-Your-Data** lets them type a question such as
*"What is the fraud rate by incident severity?"* and get back the **SQL that was run**, a **result table**
and an **auto-generated chart** from a SQLite database of 1,000 auto-insurance claims.

The default translator is a transparent, **rule-based intent parser** (no API key, no cost, fully deterministic).
It is built behind a small interface so it can be **swapped for LLM-based SQL generation** — and the same
safety guard protects both.

## ✨ Highlights
| | |
|---|---|
| 🗄️ **Data** | 1,000 insurance claims in SQLite (39 source columns + derived age group, time of day, weekday, month, fraud flag) |
| 🧠 **Intent parsing** | metric · grouping · filters · top-N ranking, covering fraud rate, claim amounts, premiums and counts |
| 🔍 **Transparent** | every answer shows its plain-English interpretation **and** the exact SQL |
| 📊 **Auto charts** | picks a bar chart (vertical/horizontal) when the result is *category + measure* |
| 🛡️ **SELECT-only** | 4 independent safety layers; destructive questions are refused, destructive SQL is blocked |
| ✅ **Verified** | 54 tests; all 7 showcase answers are cross-checked against independent pandas calculations |
| 🔌 **LLM-ready** | parser sits behind a `translate()` interface; swap tested with a fake (even malicious) translator |

## 📂 Project Structure

```text
ask-your-data/
├── data/
│   └── insurance_claims.csv          # Source data (1,000 claims). claims.db is built on first run
├── src/
│   ├── __init__.py
│   ├── metadata.py                   # Whitelists: columns, synonyms, aliases (single source of truth)
│   ├── db.py                         # CSV -> SQLite, derived columns, schema description
│   ├── parser.py                     # Rule-based intent parser (English -> Intent)
│   ├── sql_builder.py                # Intent -> parameterised SQL + plain-English description
│   ├── translator.py                 # Translator interface + rule-based implementation
│   ├── llm_translator.py             # OPTIONAL drop-in LLM translator
│   ├── guard.py                      # SELECT-only guard + read-only connection + SQLite authorizer
│   ├── charts.py                     # Automatic chart selection
│   └── engine.py                     # Orchestrates: translate -> guard -> execute -> chart
├── tests/
│   ├── conftest.py                   # Shared fixtures (DB + independent pandas view)
│   ├── test_business_questions.py    # The 7 showcase questions vs pandas
│   ├── test_parser_variety.py        # Phrasings, filters, ranking, regressions
│   ├── test_guard.py                 # Safe / unsafe SQL, read-only enforcement
│   └── test_translator_swap.py       # Swappable translator + malicious-output blocking
├── outputs/
│   ├── charts/                       # Auto-generated charts for the demo questions
│   ├── demo_results.md               # Human-readable demo report
│   └── demo_results.json
├── app.py                            # Command-line interface (interactive or one-shot)
├── demo.py                           # Runs the 7 showcase questions, saves charts + report
├── pytest.ini
├── requirements.txt                  # pandas, numpy, matplotlib
├── requirements-dev.txt              # pytest
├── requirements-llm.txt              # anthropic (optional)
├── .gitignore
└── README.md
```

## 🏗️ Architecture

```mermaid
flowchart LR
    Q[/"Plain-English question"/] --> T{{"Translator<br/>(swappable)"}}
    T -->|default| R["Rule-based parser<br/>metric · group · filters · top-N"]
    T -.->|optional| L["LLM translator"]
    R --> S["Parameterised SQL<br/>whitelisted identifiers"]
    L --> S
    S --> G["Safety guard<br/>SELECT-only checks"]
    G --> D[("SQLite<br/>read-only connection<br/>+ authorizer")]
    D --> O["Result table"]
    O --> C["Auto chart"]
    O --> A(["Answer:<br/>interpretation + SQL + table + chart"])
    C --> A
```

**How the rule-based parser reads a question** — each step "consumes" the words it understood so they can't be matched twice:

1. **Numeric filters** — `over 60000`, `above 1,500`, `aged over 50`, `between 10k and 20k`, `60k`
2. **Grouping** — `by severity`, `per state`, `in each city`, `which hobby has…`, `by state and severity`
3. **Category values** — `Major Damage`, `Ohio` / `OH`, `women`, `BMW`, `theft` (longest match wins, so *West Virginia* ≠ *Virginia* and *female* ≠ *male*)
4. **Metric** — fraud rate, count, average, total, max/min, or a top-N list of claims
5. **Ranking** — `top 5`, `lowest 3`, `highest`, `most`, `rank`
6. **Fraud words** — "fraudulent claims" becomes a filter unless the question asks for a *rate*

## 🗣️ What You Can Ask

| Dimension | Supported examples |
|---|---|
| **Metrics** | fraud rate · number of claims · average / total / highest / lowest claim amount · injury / property / vehicle claim · annual premium · deductible · age |
| **Group by** | incident severity · incident type · collision type · state · city · gender · education · occupation · hobby · car make / model / year · age group · time of day · hour · month · weekday · authorities contacted · deductible · policy limit · fraud status |
| **Filters** | any category value (`Ohio`, `Major Damage`, `women`, `BMW`) · numeric comparisons (`over`, `under`, `at least`, `between`, `older than`) · `fraudulent` / `legitimate` · `with / without a police report` |
| **Ranking** | `top 5 …` · `lowest 3 …` · `which state has the highest …` · `rank … by …` · `show the 5 largest claims` |

## 🎬 Demo: 7 Business Questions

Everything below is real output from `python demo.py`.

### 1. What is the fraud rate by incident severity?
> Fraud rate (% of claims that are fraudulent) | grouped by incident severity

```sql
SELECT incident_severity, ROUND(100.0 * AVG(fraud_flag), 1) AS fraud_rate_pct, COUNT(*) AS n_claims
FROM claims
GROUP BY incident_severity
ORDER BY fraud_rate_pct DESC, incident_severity
```

| incident_severity | fraud_rate_pct | n_claims |
|---|---|---|
| Major Damage | 60.5 | 276 |
| Total Loss | 12.9 | 280 |
| Minor Damage | 10.7 | 354 |
| Trivial Damage | 6.7 | 90 |

![What is the fraud rate by incident severity?](outputs/charts/what_is_the_fraud_rate_by_incident_severity.png)

### 2. How many claims were filed in each state?
> Number of claims | grouped by incident state

```sql
SELECT incident_state, COUNT(*) AS claims
FROM claims
GROUP BY incident_state
ORDER BY claims DESC, incident_state
```

| incident_state | claims |
|---|---|
| NY | 262 |
| SC | 248 |
| WV | 217 |
| NC | 110 |
| VA | 110 |
| PA | 30 |
| OH | 23 |

![How many claims were filed in each state?](outputs/charts/how_many_claims_were_filed_in_each_state.png)

### 3. What is the average claim amount by incident type?
> Average claim amount | grouped by incident type

```sql
SELECT incident_type, ROUND(AVG(total_claim_amount), 2) AS avg_total_claim_amount, COUNT(*) AS n_claims
FROM claims
GROUP BY incident_type
ORDER BY avg_total_claim_amount DESC, incident_type
```

| incident_type | avg_total_claim_amount | n_claims |
|---|---|---|
| Single Vehicle Collision | 64,445.46 | 403 |
| Multi-vehicle Collision | 61,637.02 | 419 |
| Vehicle Theft | 5,517.23 | 94 |
| Parked Car | 5,308.21 | 84 |

![What is the average claim amount by incident type?](outputs/charts/what_is_the_average_claim_amount_by_incident_type.png)

### 4. Show the top 5 hobbies by fraud rate
> Fraud rate (% of claims that are fraudulent) | grouped by hobby | highest first, top 5

> ℹ️ Ranking ignores groups with fewer than 10 claims (too small to be reliable).

```sql
SELECT insured_hobbies, ROUND(100.0 * AVG(fraud_flag), 1) AS fraud_rate_pct, COUNT(*) AS n_claims
FROM claims
GROUP BY insured_hobbies
HAVING COUNT(*) >= 10
ORDER BY fraud_rate_pct DESC, insured_hobbies
LIMIT 5
```

| insured_hobbies | fraud_rate_pct | n_claims |
|---|---|---|
| chess | 82.6 | 46 |
| cross-fit | 74.3 | 35 |
| yachting | 30.2 | 53 |
| board-games | 29.2 | 48 |
| polo | 27.7 | 47 |

![Show the top 5 hobbies by fraud rate](outputs/charts/show_the_top_5_hobbies_by_fraud_rate.png)

### 5. What is the average annual premium by age group?
> Average annual premium | grouped by age group

```sql
SELECT age_group, ROUND(AVG(policy_annual_premium), 2) AS avg_policy_annual_premium, COUNT(*) AS n_claims
FROM claims
GROUP BY age_group
ORDER BY age_group
```

| age_group | avg_policy_annual_premium | n_claims |
|---|---|---|
| 18-29 | 1,241.33 | 155 |
| 30-39 | 1,254.67 | 400 |
| 40-49 | 1,276.34 | 318 |
| 50-59 | 1,234.31 | 100 |
| 60+ | 1,215.8 | 27 |

![What is the average annual premium by age group?](outputs/charts/what_is_the_average_annual_premium_by_age_group.png)

### 6. What is the total claim amount of fraudulent claims in Ohio?
> Total claim amount | where Incident state = OH and fraudulent claims only

```sql
SELECT ROUND(SUM(total_claim_amount), 2) AS sum_total_claim_amount
FROM claims
WHERE incident_state = 'OH' AND fraud_flag = 1
```

| sum_total_claim_amount |
|---|
| 581,190 |

### 7. How many major damage claims are over 60000?
> Number of claims | where claim amount > 60,000 and Incident severity = Major Damage

```sql
SELECT COUNT(*) AS claims
FROM claims
WHERE total_claim_amount > 60000 AND incident_severity = 'Major Damage'
```

| claims |
|---|
| 163 |

### Example CLI session

```text
$ python app.py "Show the top 5 hobbies by fraud rate"

Interpretation: Fraud rate (% of claims that are fraudulent) | grouped by hobby | highest first, top 5
Note: Ranking ignores groups with fewer than 10 claims (too small to be reliable).

SQL:
SELECT insured_hobbies, ROUND(100.0 * AVG(fraud_flag), 1) AS fraud_rate_pct, COUNT(*) AS n_claims
FROM claims
GROUP BY insured_hobbies
HAVING COUNT(*) >= 10
ORDER BY fraud_rate_pct DESC, insured_hobbies
LIMIT 5

insured_hobbies  fraud_rate_pct  n_claims
          chess            82.6        46
      cross-fit            74.3        35
       yachting            30.2        53
    board-games            29.2        48
           polo            27.7        47

Chart saved: outputs/charts/session/show_the_top_5_hobbies_by_fraud_rate.png
```

## 🛡️ Safety by Design

Natural-language-to-SQL is only useful if it can't hurt the database. Four independent layers mean **no single bug can cause a destructive query**:

| Layer | What it does |
|---|---|
| **1. Refusal + whitelists** | Write-intent questions (*delete, drop, update…*) are refused before parsing. Column names in SQL only ever come from fixed whitelists, and user-supplied values are **bound parameters** (`?`), so they can never alter the query structure. |
| **2. SQL guard** (`guard.py`) | Accepts a single `SELECT` / `WITH … SELECT` only: no write keywords, no comments, no multiple statements, no tables other than `claims`. Keywords inside string literals are handled correctly. |
| **3. Read-only connection** | SQLite is opened with `mode=ro` plus `PRAGMA query_only = ON`. |
| **4. SQLite authorizer** | The database engine itself denies every operation except `SELECT`, column reads and functions. |

```text
$ python app.py "delete all claims"

Refused: This tool only answers read-only analytics questions; it never modifies or deletes data.
```

The test suite attacks layers 2–4 directly (including a simulated LLM that returns `DROP TABLE claims`) and asserts the table still holds 1,000 rows.

## ✅ Testing

```bash
pip install -r requirements-dev.txt
python -m pytest -q        # 54 passed
```

| Test file | What it proves |
|---|---|
| `test_business_questions.py` | Each of the 7 showcase answers equals an **independent pandas calculation** |
| `test_parser_variety.py` | Different phrasings, state codes vs names, `West Virginia` vs `Virginia`, `female` vs `male`, `k` suffixes, `between`, weekday order, top-N lists, destructive and injection-style questions |
| `test_guard.py` | 16 safe/unsafe SQL cases; DELETE/DROP/UPDATE rejected even on the raw connection |
| `test_translator_swap.py` | A different translator runs through the same engine, and malicious SQL from it is blocked |

**Stress-testing found and fixed real bugs**, each now a regression test. For example, *"which occupation has the most fraud claims"* was originally answered as an *average claim amount*, and *"fraud rate when police report is available"* silently dropped its condition.

## 🔌 Swapping in an LLM (agentic-AI extension)

Any object with a `translate(question) -> Translation(sql, params, interpretation, notes)` method can replace the
rule-based parser. `src/llm_translator.py` is a ready-made implementation using the Anthropic API:

```bash
pip install -r requirements-llm.txt
export ANTHROPIC_API_KEY=your_key_here
python app.py --llm "Which hobby has the most fraud among men over 40?"
```

The model only *proposes* SQL — the engine still runs the same guard and read-only execution on it.
> **Note:** the swap mechanism and guard are covered by tests using a fake translator. The live API call
> path is implemented but not exercised by the test suite (it needs your API key).

## 🚀 How to Run

```bash
# 1. Clone
git clone https://github.com/harshpaswanpro/ask-your-data.git
cd ask-your-data

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Ask questions
python app.py                                   # interactive session
python app.py "fraud rate by incident severity" # one-shot
python demo.py                                  # regenerate the 7 demo charts + report
```
The SQLite database (`data/claims.db`) is built automatically from the CSV on first run.

## ⚠️ Limitations & Next Steps
- **Rule-based means bounded:** it understands the vocabulary in `metadata.py`; unfamiliar phrasing gets a helpful
  message with examples instead of a guess. The LLM translator is the route to open-ended questions.
- **One grouping at a time:** *"by state and severity"* uses the first and tells you the second was ignored.
- **Small groups are noisy:** ranking queries ignore groups with fewer than 10 claims, and say so.
- **"State" means the incident state** (policy state is available as *"policy state"*).
- **Next steps:** two-dimensional grouping with heatmaps, a Streamlit front-end, conversational follow-ups
  (*"now only for Ohio"*), and a multi-table schema with joins.

---
<p align="center">Built by <a href="https://github.com/harshpaswanpro">Harsh Paswan</a></p>
