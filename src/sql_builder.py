"""Intent -> parameterised SQL. Identifiers come from whitelists; values are bound parameters."""
from . import metadata as md

MIN_GROUP_FOR_RANKING = 10
LIST_COLS = "claim_id, incident_type, incident_severity, incident_state, fraud_status, total_claim_amount"


def metric_expr(it):
    if it.metric == "fraud_rate":
        return "ROUND(100.0 * AVG(fraud_flag), 1)", "fraud_rate_pct"
    if it.metric == "count":
        return "COUNT(*)", "claims"
    agg = {"avg": "AVG", "sum": "SUM", "max": "MAX", "min": "MIN"}[it.metric]
    return f"ROUND({agg}({it.field}), 2)", f"{it.metric}_{it.field}"


def build_sql(it):
    """Returns (sql, params, notes)."""
    notes = list(it.notes)
    where, params = [], []
    for col, op, val in it.filters:
        if col not in md.ALLOWED_FILTER_COLS:
            raise ValueError(f"column not allowed in filters: {col}")
        if op == "IN":
            where.append(f"{col} IN ({', '.join('?' * len(val))})"); params += val
        else:
            where.append(f"{col} {op} ?"); params.append(val)
    where_sql = f"\nWHERE {' AND '.join(where)}" if where else ""

    if it.metric == "list":
        direction = "ASC" if it.order == "asc" else "DESC"
        sql = (f"SELECT {LIST_COLS}\nFROM claims{where_sql}\n"
               f"ORDER BY {it.field} {direction}\nLIMIT {int(it.limit)}")
        return sql, params, notes

    expr, alias = metric_expr(it)
    if not it.group_by:
        return f"SELECT {expr} AS {alias}\nFROM claims{where_sql}", params, notes

    g = it.group_by
    select = f"SELECT {g}, {expr} AS {alias}" + ("" if it.metric == "count" else ", COUNT(*) AS n_claims")
    sql = f"{select}\nFROM claims{where_sql}\nGROUP BY {g}"
    if it.order and it.limit and it.metric in {"fraud_rate", "avg"}:
        sql += f"\nHAVING COUNT(*) >= {MIN_GROUP_FOR_RANKING}"
        notes.append(f"Ranking ignores groups with fewer than {MIN_GROUP_FOR_RANKING} claims (too small to be reliable).")
    if it.order:
        sql += f"\nORDER BY {alias} {'ASC' if it.order == 'asc' else 'DESC'}, {g}"
    elif g in md.ORDERED_DIMS:
        sql += f"\nORDER BY {md.ORDER_EXPR.get(g, g)}"
    else:
        sql += f"\nORDER BY {alias} DESC, {g}"
    if it.limit:
        sql += f"\nLIMIT {int(it.limit)}"
    return sql, params, notes


def sql_for_display(sql, params):
    """Inline the bound parameters so humans can read/copy the query."""
    out, i = [], 0
    for ch in sql:
        if ch == "?":
            v = params[i]; i += 1
            out.append(f"'{v}'" if isinstance(v, str) else str(v))
        else:
            out.append(ch)
    return "".join(out)


def describe(it):
    """Plain-English interpretation shown to the user."""
    F = md.FRIENDLY
    if it.metric == "list":
        what = f"{it.limit} {'smallest' if it.order == 'asc' else 'largest'} claims by claim amount"
    elif it.metric == "fraud_rate":
        what = "Fraud rate (% of claims that are fraudulent)"
    elif it.metric == "count":
        what = "Number of claims"
    else:
        what = f"{ {'avg': 'Average', 'sum': 'Total', 'max': 'Highest', 'min': 'Lowest'}[it.metric] } {F[it.field]}"
    parts = [what]
    if it.group_by:
        parts.append(f"grouped by {F[it.group_by].lower()}")
    if it.order and it.group_by:
        parts.append(f"{'lowest' if it.order == 'asc' else 'highest'} first" + (f", top {it.limit}" if it.limit else ""))
    if it.filters:
        f = []
        for col, op, val in it.filters:
            name = "fraud" if col == "fraud_flag" else F.get(col, col)
            if col == "fraud_flag":
                f.append("fraudulent claims only" if val == 1 else "legitimate claims only")
            elif op == "IN":
                f.append(f"{name} in {', '.join(map(str, val))}")
            else:
                f.append(f"{name} {op} {val:,}" if isinstance(val, (int, float)) else f"{name} = {val}")
        parts.append("where " + " and ".join(f))
    return " | ".join(parts)
