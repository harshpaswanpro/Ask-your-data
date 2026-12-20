"""Rule-based intent parser: plain English -> structured Intent.

Pipeline:  numeric filters -> grouping dimension -> categorical values -> fraud words
           -> metric -> ranking (top-N / highest / lowest)
Matched phrases are "consumed" (blanked out) so they cannot be matched twice.
"""
import re
from dataclasses import dataclass, field as dc_field
from . import metadata as md

NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
            "nine": 9, "ten": 10}
NUM = r"(?:\d+|" + "|".join(NUMWORDS) + r")"


class Unsupported(Exception):
    """The question could not be mapped to a supported analysis."""


class Refused(Exception):
    """The question asks for a write/destructive action."""


@dataclass
class Intent:
    metric: str = None                   # fraud_rate | count | avg | sum | max | min | list
    field: str = None                    # numeric column for avg/sum/max/min/list
    group_by: str = None
    filters: list = dc_field(default_factory=list)      # (column, operator, value)
    order: str = None                    # "desc" | "asc"
    limit: int = None
    notes: list = dc_field(default_factory=list)


# ---------------------------------------------------------------- helpers
DESTRUCTIVE = re.compile(r"\b(delete|drop|truncate|alter|insert|update|attach|pragma|vacuum|wipe)\b")
FRAUD_RATE = re.compile(r"fraud\w*\s+(?:rate|ratio|percentage|percent|share|proportion|%)|"
                        r"(?:rate|percentage|percent|share|proportion)\s+of\s+(?:\w+\s+){0,3}fraud|fraud\s*%")
COUNT_W = re.compile(r"\b(?:how many|number of|count(?: of)?|no of)\b")
AVG_W = re.compile(r"\b(?:average|avg|mean|typical)\b")
SUM_W = re.compile(r"\b(?:total|sum|overall|combined|aggregate)\b")
MAX_W = re.compile(r"\b(?:max|maximum|highest|largest|biggest|greatest|most expensive)\b")
MIN_W = re.compile(r"\b(?:min|minimum|lowest|smallest|cheapest|least expensive)\b")
HIGH_W = re.compile(r"\b(?:highest|most|largest|biggest|greatest|worst|riskiest|top)\b")
LOW_W = re.compile(r"\b(?:lowest|least|fewest|smallest|bottom|safest)\b")
NON_FRAUD = re.compile(r"\b(?:non fraud\w*|not fraud\w*|legitimate|genuine)\b")
FRAUD_W = re.compile(r"\bfraud\w*\b")
RANK_W = re.compile(r"\brank(?:ed|ing|s)?\b")
AGE_METRIC = re.compile(r"\b(?:average|avg|mean|oldest|youngest|max|min)\s+(?:customer\s+|insured\s+)?age\b")

GROUP_PRE = re.compile(
    r"(?:\b(?:by|per|each|every|across|which|what|whose)"
    rf"|\b(?:top|bottom)(?: {NUM})?"
    rf"|\b(?:highest|lowest|most|least|fewest|largest|smallest|biggest|greatest|worst)(?: common| {NUM})?"
    r")\s+(?:the |a |an |different |distinct )?$")
GROUP_POST = re.compile(r"^\s*(?:has|have|with|had|is|are)\s+(?:the\s+)?"
                        r"(?:highest|lowest|most|least|fewest|largest|biggest|greatest|worst|top)")

OPS = [  # (regex, operator) - order matters (specific first)
    (r"at least|minimum of|no less than|greater than or equal to", ">="),
    (r"at most|up to|no more than|maximum of|less than or equal to", "<="),
    (r"more than|greater than|higher than|larger than|bigger than|over|above|exceeding|exceeds|exceed", ">"),
    (r"less than|lower than|smaller than|fewer than|under|below|beneath", "<"),
    (r"older than", "age>"), (r"younger than", "age<"),
]
SUFFIX = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "lakh": 1e5, "lakhs": 1e5}


def normalise(q):
    t = q.lower()
    t = re.sub(r"[?!;:()\"\u20b9$]", " ", t).replace("-", " ")
    return re.sub(r"\s+", " ", t).strip()


def _blank(text, span):
    s, e = span
    return text[:s] + " " * (e - s) + text[e:]


def _num(txt, suffix=None):
    v = float(txt.replace(",", "")) * SUFFIX.get(suffix, 1)
    return int(v) if v == int(v) else v


def _nearest_field(before, after):
    """Which numeric column does a number refer to? Nearest keyword before it, else after it."""
    kw = [("age", r"\bages?\b|\baged\b|\byears? old\b"), ("policy_annual_premium", r"premiums?"),
          ("policy_deductable", r"deductibles?"), ("months_as_customer", r"months as|tenure"),
          ("injury_claim", r"injury"), ("property_claim", r"property"), ("vehicle_claim", r"vehicle claim"),
          ("total_claim_amount", r"claims?|amount|payouts?")]
    best = None
    for col, pat in kw:
        for m in re.finditer(pat, before):
            if best is None or m.end() > best[0]:
                best = (m.end(), col)
    if best:
        return best[1]
    best = None
    for col, pat in kw:
        m = re.search(pat, after)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), col)
    return best[1] if best else "total_claim_amount"


class RuleBasedParser:
    def __init__(self, category_values):
        """category_values: {column: [distinct values]} loaded from the database."""
        self.values = category_values
        self._candidates = self._build_candidates()

    # -------------------------------------------------- value matching setup
    def _build_candidates(self):
        cands = []
        for col in md.FILTER_COLS:
            for v in self.values.get(col, []):
                p = str(v).lower().replace("-", " ")
                if p in md.IGNORE_VALUES or p.isdigit() or len(p) < 2:
                    continue
                cands.append((p, col, v))
        for p, (col, v) in md.ALIASES.items():
            cands.append((p, col, v))
        for p, code in md.STATE_NAMES.items():
            cands.append((p, "incident_state", code))
        return sorted(cands, key=lambda c: -len(c[0]))

    # -------------------------------------------------- main entry point
    def parse(self, question):
        if DESTRUCTIVE.search(question.lower()):
            raise Refused("This tool only answers read-only analytics questions; "
                          "it never modifies or deletes data.")
        t = normalise(question)
        work, it = t, Intent()

        work = self._numeric_filters(t, work, it)
        work, group_cols, mentioned = self._dimensions(t, work)
        work = self._value_filters(question, work, it)
        self._feature_filters(t, mentioned, group_cols, it)

        if len(group_cols) > 1:
            it.notes.append(f"Only one grouping is supported; used '{md.FRIENDLY[group_cols[0]]}', "
                            f"ignored '{md.FRIENDLY[group_cols[1]]}'.")
        it.group_by = group_cols[0] if group_cols else None
        if not it.group_by and re.search(r"\b(?:vs|versus|compare|compared|comparison|against)\b", t):
            for col, op, val in it.filters:                 # "fraud rate in Ohio vs Virginia" -> side by side
                if op == "IN":
                    it.group_by = col
                    it.notes.append(f"Compared the {md.FRIENDLY[col].lower()} values side by side.")
                    break

        self._ranking(t, work, it)
        self._metric(t, work, it)
        self._fraud_filter(work, it)
        if it.metric is None:
            raise Unsupported("I couldn't work out what to calculate.")
        return it

    # -------------------------------------------------- numeric filters
    def _numeric_filters(self, t, work, it):
        num = rf"(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?P<suf>k|thousand|million|lakhs?|m)?\b"
        m = re.search(rf"\bbetween\s+{num.replace('num', 'a').replace('suf', 'sa')}\s+(?:and|to)\s+"
                      rf"{num.replace('num', 'b').replace('suf', 'sb')}", t)
        if m:
            col = _nearest_field(t[:m.start()][-35:], t[m.end():][:20])
            it.filters += [(col, ">=", _num(m["a"], m["sa"])), (col, "<=", _num(m["b"], m["sb"]))]
            work = _blank(work, m.span())
        for pat, op in OPS:
            for m in re.finditer(rf"\b(?:{pat})\s+{num}", work):
                if op.startswith("age"):
                    col, op2 = "age", op[3:]
                else:
                    col, op2 = _nearest_field(t[:m.start()][-35:], t[m.end():][:20]), op
                it.filters.append((col, op2, _num(m["num"], m["suf"])))
                work = _blank(work, m.span())
        return work

    # -------------------------------------------------- grouping dimension
    def _dimensions(self, t, work):
        hits = []
        for col, syns in md.DIMENSIONS.items():
            for s in syns:
                for m in re.finditer(rf"\b{re.escape(s)}(?:s|es)?\b", t):
                    hits.append((m.start(), m.end(), col))
        hits.sort(key=lambda h: (-(h[1] - h[0]), h[0]))
        chosen, taken = [], []
        for s, e, col in hits:                                   # longest phrase wins on overlap
            if not any(s < b and e > a for a, b in taken):
                chosen.append((s, e, col)); taken.append((s, e))
        group_cols, mentioned, prev_end, prev_was_group = [], set(), None, False
        for s, e, col in sorted(chosen):
            joined = prev_was_group and t[prev_end:s].strip() in {"and", "&", ","}   # "by state and severity"
            is_group = joined or GROUP_PRE.search(t[max(0, s - 40):s]) or GROUP_POST.match(t[e:e + 30])
            if is_group and col not in group_cols:
                group_cols.append(col)
            prev_end, prev_was_group = e, bool(is_group)
            mentioned.add(col)
            work = _blank(work, (s, e))
        return work, group_cols, mentioned

    # -------------------------------------------------- yes/no features ("with a police report")
    def _feature_filters(self, t, mentioned, group_cols, it):
        for col, name in [("police_report_available", "police report"), ("property_damage", "property damage")]:
            if col in mentioned and col not in group_cols:
                negative = re.search(rf"\b(?:no|without|missing|not)\s+(?:a\s+|any\s+)?{name}|"
                                     rf"{name}\s+(?:is\s+|was\s+)?(?:not|unavailable|missing)", t)
                it.filters.append((col, "=", "No" if negative else "Yes"))

    # -------------------------------------------------- categorical values
    def _value_filters(self, question, work, it):
        found = {}
        if not question.isupper():                     # state codes must be typed in capitals
            for code in re.findall(r"\b(NC|NY|OH|PA|SC|VA|WV)\b", question):
                found.setdefault("incident_state", []).append(code)
        for p, col, v in self._candidates:
            m = re.search(rf"\b{re.escape(p)}(?:s)?\b", work)
            if m:
                found.setdefault(col, []).append(v)
                work = _blank(work, m.span())
        for col, vals in found.items():
            vals = list(dict.fromkeys(vals))
            it.filters.append((col, "=", vals[0]) if len(vals) == 1 else (col, "IN", vals))
        return work

    # -------------------------------------------------- fraud as a filter
    def _fraud_filter(self, work, it):
        if it.metric == "fraud_rate" or it.group_by == "fraud_status":
            return
        if NON_FRAUD.search(work):
            it.filters.append(("fraud_flag", "=", 0))
        elif FRAUD_W.search(work):
            it.filters.append(("fraud_flag", "=", 1))

    # -------------------------------------------------- ranking / top-N
    def _ranking(self, t, work, it):
        words = "top|bottom|first|highest|lowest|largest|biggest|smallest"
        n = re.search(rf"\b(?P<w>{words})\s+(?P<n>{NUM})\b", t) or \
            re.search(rf"\b(?P<n>{NUM})\s+(?P<w>{words})\b", t)
        high, low = HIGH_W.search(work), LOW_W.search(work)
        if n:
            it.limit = NUMWORDS.get(n["n"]) or int(n["n"])
            it.order = "asc" if n["w"] in {"bottom", "lowest", "smallest"} else "desc"
        elif RANK_W.search(t):
            it.order = "desc"
        elif (high or low) and it.group_by:
            it.order = "desc" if high else "asc"
            it.limit = 5 if re.search(r"\b(?:top|bottom)\b", t) else 1
        elif re.search(r"\b(?:top|bottom)\b", t) and it.group_by:
            it.order, it.limit = ("asc" if re.search(r"\bbottom\b", t) else "desc"), 5

    # -------------------------------------------------- metric
    def _metric(self, t, work, it):
        grouped, ranked = bool(it.group_by), bool(it.order)
        if FRAUD_RATE.search(work):
            it.metric = "fraud_rate"; return
        if COUNT_W.search(work):
            it.metric = "count"; return

        fld = None
        for col, pat in md.FIELDS:
            if re.search(rf"\b(?:{pat})\b", work):
                fld = col
                break
        if fld is None and AGE_METRIC.search(t):
            fld = "age"
        bare_claim = bool(re.search(r"\bclaims?\b", work))     # the word "claims" alone is not a measure

        if (bare_claim and it.order and not grouped and it.limit and not AVG_W.search(work)
                and fld in (None, "total_claim_amount")):
            it.metric, it.field = "list", "total_claim_amount"             # "show the 5 largest claims"
        elif AVG_W.search(work):
            it.metric, it.field = "avg", fld or "total_claim_amount"
        elif SUM_W.search(work) and fld:
            it.metric, it.field = "sum", fld
        elif SUM_W.search(work):
            it.metric = "count"
            it.notes.append("'Total claims' was read as a count of claims; say 'total claim amount' for money.")
        elif (MAX_W.search(work) or MIN_W.search(work)) and not grouped and (fld or bare_claim):
            it.metric, it.field = ("max" if MAX_W.search(work) else "min"), fld or "total_claim_amount"
            it.order = it.limit = None
        elif fld and grouped:
            it.metric, it.field = "avg", fld
            it.notes.append(f"Assumed you meant the average {md.FRIENDLY[fld]}.")
        elif grouped:
            it.metric = "count"
        elif FRAUD_W.search(work):
            it.metric = "count"
        if it.metric == "list":
            it.order = it.order or "desc"
