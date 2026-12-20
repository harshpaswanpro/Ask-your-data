# Demo results

## 1. What is the fraud rate by incident severity?
*Fraud rate (% of claims that are fraudulent) | grouped by incident severity*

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

![chart](charts/what_is_the_fraud_rate_by_incident_severity.png)

## 2. How many claims were filed in each state?
*Number of claims | grouped by incident state*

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

![chart](charts/how_many_claims_were_filed_in_each_state.png)

## 3. What is the average claim amount by incident type?
*Average claim amount | grouped by incident type*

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

![chart](charts/what_is_the_average_claim_amount_by_incident_type.png)

## 4. Show the top 5 hobbies by fraud rate
*Fraud rate (% of claims that are fraudulent) | grouped by hobby | highest first, top 5*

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

![chart](charts/show_the_top_5_hobbies_by_fraud_rate.png)

## 5. What is the average annual premium by age group?
*Average annual premium | grouped by age group*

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

![chart](charts/what_is_the_average_annual_premium_by_age_group.png)

## 6. What is the total claim amount of fraudulent claims in Ohio?
*Total claim amount | where Incident state = OH and fraudulent claims only*

```sql
SELECT ROUND(SUM(total_claim_amount), 2) AS sum_total_claim_amount
FROM claims
WHERE incident_state = 'OH' AND fraud_flag = 1
```
| sum_total_claim_amount |
|---|
| 581,190 |

## 7. How many major damage claims are over 60000?
*Number of claims | where claim amount > 60,000 and Incident severity = Major Damage*

```sql
SELECT COUNT(*) AS claims
FROM claims
WHERE total_claim_amount > 60000 AND incident_severity = 'Major Damage'
```
| claims |
|---|
| 163 |
