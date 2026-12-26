// Turns a plain question into one read-only query. No guessing: if a word is missing, it says so.
import D from './data.json'
const KEYS = Object.keys(D.groups), NAME = { incident_severity: 'damage', incident_type: 'type of incident', incident_state: 'state', auto_make: 'car brand', time_of_day: 'time of day', age_group: 'age', insured_sex: 'sex', witnesses: 'witnesses' }
const GROUP = [['time_of_day', /time of day|\btime\b|\bhour|night|morning|evening|when\b/], ['incident_severity', /severity|damage|serious|severe|\bbad\b/], ['auto_make', /make|brand|\bcars?\b|maker/], ['incident_state', /\bstates?\b|region|where\b|place/], ['age_group', /\bage|old\b|young/], ['insured_sex', /\bsex\b|gender|\bmen\b|women|\bmale/], ['witnesses', /witness/], ['incident_type', /\btype|kind|theft|collision|crash|incident/]]
const MEASURE = [['fraud', /fraud|fake|suspicious|cheat|\blie/, 'ROUND(100.0 * AVG(fraud_flag), 1)', 'fraud_rate_pct', 'Share of claims marked as fraud'], ['premium', /premium|price/, 'ROUND(AVG(policy_annual_premium), 2)', 'avg_premium', 'Average yearly premium'], ['amount', /amount|cost|expensive|money|paid|average|biggest|largest|highest|dollar/, 'ROUND(AVG(total_claim_amount), 2)', 'avg_claim', 'Average claim'], ['count', /how many|number|count|most|claims/, 'COUNT(*)', 'claims', 'Number of claims']]
export function ask(q) {
  const s = ' ' + q.toLowerCase().trim() + ' '
  if (/\b(delete|drop|update|insert|remove|change|alter|erase|truncate)\b/.test(s)) return { no: 'I only read. I never change or delete a claim.' }
  const m = MEASURE.find(x => x[1].test(s)), g = GROUP.find(x => x[1].test(s))
  if (!m || !g) return { no: !m && !g ? 'I did not understand that. Ask about fraud, amounts, premiums or numbers of claims, for example by damage, state, age or car brand.' : !g ? `I can work out “${m[4].toLowerCase()}”, but by what? Try: by damage, type, state, age, time of day or car brand.` : `By ${NAME[g[0]]}, fine. But what should I count? Try fraud, amount, premium or how many.` }
  const c = KEYS.indexOf(g[0]), n = KEYS.length, val = r => m[0] === 'fraud' ? 100 * r[n] : m[0] === 'amount' ? r[n + 1] : m[0] === 'premium' ? r[n + 2] : 1, out = D.groups[g[0]].map((name, i) => { const L = D.rows.filter(r => r[c] === i), t = L.reduce((a, r) => a + val(r), 0); return { name, n: L.length, v: m[0] === 'count' ? L.length : t / L.length } }).filter(x => x.n >= 10).sort((a, b) => b.v - a.v)
  return { title: `${m[4]}, by ${NAME[g[0]]}`, unit: m[0], rows: out, sql: `SELECT ${g[0]}, ${m[2]} AS ${m[3]}\nFROM claims\nGROUP BY ${g[0]}\nHAVING COUNT(*) >= 10\nORDER BY ${m[3]} DESC` }
}
export const fmt = (u, v) => u === 'fraud' ? v.toFixed(1) + '%' : u === 'count' ? String(v) : '$' + Math.round(v).toLocaleString('en-US')
