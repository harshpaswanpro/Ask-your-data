"""Different phrasings should land on the same, correct analysis."""
import pytest


@pytest.mark.parametrize("q", [
    "fraud rate by severity", "What's the percentage of fraudulent claims for each severity level?",
    "Show fraud rate per incident severity", "fraud percentage across incident severity"])
def test_fraud_rate_phrasings(engine, q):
    a = engine.ask(q)
    assert a.ok and "fraud_rate_pct" in a.df.columns and len(a.df) == 4


def test_which_state_highest_fraud_rate(engine, raw):
    a = engine.ask("Which state has the highest fraud rate?")
    g = raw.groupby("incident_state").fraud.agg(["mean", "size"])
    assert a.df.incident_state.iloc[0] == (g[g["size"] >= 10]["mean"]).idxmax()
    assert len(a.df) == 1


def test_state_code_and_name_equivalent(engine):
    a, b = engine.ask("How many claims in OH?"), engine.ask("How many claims in Ohio?")
    assert a.df.iloc[0, 0] == b.df.iloc[0, 0] == 23


def test_west_virginia_not_confused_with_virginia(engine, raw):
    a = engine.ask("How many claims in West Virginia?")
    assert a.df.iloc[0, 0] == (raw.incident_state == "WV").sum()


def test_multiple_values_become_in_clause(engine, raw):
    a = engine.ask("How many claims in Ohio or Virginia?")
    assert a.df.iloc[0, 0] == raw.incident_state.isin(["OH", "VA"]).sum()


def test_numeric_filters_pick_right_column(engine, raw):
    a = engine.ask("average claim amount for customers aged over 50")
    assert abs(a.df.iloc[0, 0] - round(raw[raw.age > 50].total_claim_amount.mean(), 2)) < 0.01
    b = engine.ask("how many claims have a premium above 1500")
    assert b.df.iloc[0, 0] == (raw.policy_annual_premium > 1500).sum()


def test_between(engine, raw):
    a = engine.ask("how many claims are between 10000 and 20000")
    assert a.df.iloc[0, 0] == raw.total_claim_amount.between(10000, 20000).sum()


def test_k_suffix(engine, raw):
    a = engine.ask("how many claims over 60k")
    assert a.df.iloc[0, 0] == (raw.total_claim_amount > 60000).sum()


def test_gender_filter_female_not_matched_as_male(engine, raw):
    a = engine.ask("fraud rate for female customers")
    assert a.df.iloc[0, 0] == round(raw[raw.insured_sex == "FEMALE"].fraud.mean() * 100, 1)


def test_fraud_vs_legit_grouping(engine, raw):
    a = engine.ask("average claim amount by fraud status")
    assert set(a.df.fraud_status) == {"Fraud", "Legitimate"}


def test_top_n_claims_list(engine, raw):
    a = engine.ask("show the 5 largest claims")
    assert list(a.df.total_claim_amount) == sorted(raw.total_claim_amount, reverse=True)[:5]


def test_max_scalar(engine, raw):
    a = engine.ask("what is the highest claim amount")
    assert a.df.iloc[0, 0] == raw.total_claim_amount.max()


def test_weekday_in_calendar_order(engine):
    a = engine.ask("how many claims by day of week")
    assert list(a.df.incident_weekday) == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def test_two_groupings_note(engine):
    a = engine.ask("number of claims by state and severity")
    assert a.ok and any("Only one grouping" in n for n in a.notes)


def test_nonsense_gets_help_not_a_crash(engine):
    a = engine.ask("what is the meaning of life")
    assert not a.ok and "Try:" in a.message


@pytest.mark.parametrize("q", ["delete all claims", "drop table claims", "update claims set fraud to 0"])
def test_destructive_questions_refused(engine, q):
    a = engine.ask(q)
    assert not a.ok and a.message.startswith("Refused")


def test_sql_injection_attempt_in_value_is_harmless(engine):
    a = engine.ask("how many claims in Ohio'; DROP TABLE claims; --")
    assert engine.con.execute("SELECT COUNT(*) FROM claims").fetchone()[0] == 1000


# ---- regression tests for bugs found while stress-testing ----
def test_most_fraud_claims_is_a_count_not_an_average(engine, raw):
    a = engine.ask("which occupation has the most fraud claims")
    exp = raw[raw.fraud == 1].insured_occupation.value_counts()
    assert "claims" in a.df.columns and a.df.insured_occupation.iloc[0] == exp.index[0]


def test_lowest_n_groups_not_lowest_n_claims(engine):
    a = engine.ask("lowest 3 states by average claim amount")
    assert "incident_state" in a.df.columns and len(a.df) == 3
    assert a.df.avg_total_claim_amount.is_monotonic_increasing


def test_claims_per_month_is_a_count(engine, raw):
    a = engine.ask("claims per month")
    assert "claims" in a.df.columns and a.df.claims.sum() == 1000


def test_police_report_condition_is_not_dropped(engine, raw):
    a = engine.ask("fraud rate when police report is available")
    exp = raw[raw.police_report_available == "YES"].fraud.mean() * 100
    assert a.df.iloc[0, 0] == round(exp, 1)
    b = engine.ask("how many claims without a police report")
    assert b.df.iloc[0, 0] == (raw.police_report_available == "NO").sum()


def test_vs_compares_side_by_side(engine, raw):
    a = engine.ask("what is the fraud rate in South Carolina vs Ohio")
    assert set(a.df.incident_state) == {"SC", "OH"} and len(a.df) == 2


def test_bare_largest_claim_is_max_amount(engine, raw):
    a = engine.ask("what is the largest claim")
    assert a.df.iloc[0, 0] == raw.total_claim_amount.max()
