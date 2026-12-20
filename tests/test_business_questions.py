"""The 7 business questions from the README, each verified against an independent pandas calculation."""
import pytest


def test_q1_fraud_rate_by_severity(engine, raw):
    a = engine.ask("What is the fraud rate by incident severity?")
    exp = (raw.groupby("incident_severity").fraud.mean() * 100).round(1)
    got = a.df.set_index("incident_severity").fraud_rate_pct
    assert a.ok and (got.sort_index() == exp.sort_index()).all()


def test_q2_claims_per_state(engine, raw):
    a = engine.ask("How many claims were filed in each state?")
    exp = raw.groupby("incident_state").size()
    assert dict(zip(a.df.incident_state, a.df.claims)) == exp.to_dict()


def test_q3_avg_claim_by_incident_type(engine, raw):
    a = engine.ask("What is the average claim amount by incident type?")
    exp = raw.groupby("incident_type").total_claim_amount.mean().round(2)
    got = a.df.set_index("incident_type").avg_total_claim_amount
    assert (got.sort_index() - exp.sort_index()).abs().max() < 0.01


def test_q4_top5_hobbies_by_fraud_rate(engine, raw):
    a = engine.ask("Show the top 5 hobbies by fraud rate")
    g = raw.groupby("insured_hobbies").fraud.agg(["mean", "size"])
    exp = (g[g["size"] >= 10]["mean"] * 100).round(1).sort_values(ascending=False).head(5)
    assert len(a.df) == 5 and list(a.df.insured_hobbies) == list(exp.index)
    assert any("fewer than 10" in n for n in a.notes)


def test_q5_avg_premium_by_age_group(engine, raw):
    a = engine.ask("What is the average annual premium by age group?")
    bands = [(0, 29, "18-29"), (30, 39, "30-39"), (40, 49, "40-49"), (50, 59, "50-59"), (60, 200, "60+")]
    for lo, hi, label in bands:
        exp = round(raw[(raw.age >= lo) & (raw.age <= hi)].policy_annual_premium.mean(), 2)
        got = a.df.loc[a.df.age_group == label, "avg_policy_annual_premium"].iloc[0]
        assert abs(got - exp) < 0.01
    assert list(a.df.age_group) == ["18-29", "30-39", "40-49", "50-59", "60+"]   # natural order


def test_q6_total_claim_amount_fraud_in_ohio(engine, raw):
    a = engine.ask("What is the total claim amount of fraudulent claims in Ohio?")
    exp = raw[(raw.incident_state == "OH") & (raw.fraud == 1)].total_claim_amount.sum()
    assert abs(a.df.iloc[0, 0] - exp) < 0.01


def test_q7_major_damage_over_60000(engine, raw):
    a = engine.ask("How many major damage claims are over 60000?")
    exp = ((raw.incident_severity == "Major Damage") & (raw.total_claim_amount > 60000)).sum()
    assert a.df.iloc[0, 0] == exp
