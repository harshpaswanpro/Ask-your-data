"""Automatic chart selection from a query result."""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from . import metadata as md

COLOR = "#1f3a5f"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
                     "axes.titleweight": "bold"})


def slugify(text, n=60):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:n]


def auto_chart(df, title, path):
    """Bar chart when the result is 'one category column + one measure'. Returns path or None."""
    if df is None or len(df) < 2 or len(df) > 40:
        return None
    cat = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    num = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and c != "n_claims"]
    if not cat or not num:
        # numeric-only categories (e.g. hour of day, car year): first col is the category
        if len(df.columns) >= 2 and pd.api.types.is_numeric_dtype(df.iloc[:, 0]) and num[1:]:
            cat, num = [df.columns[0]], [num[1]]
        else:
            return None
    x, y = cat[0], num[0]
    labels = df[x].astype(str).tolist()
    horizontal = len(df) > 6 or max(map(len, labels)) > 14

    fig, ax = plt.subplots(figsize=(8, max(3.2, 0.42 * len(df) + 1.5)) if horizontal else (7.5, 4))
    if horizontal:
        bars = ax.barh(labels, df[y], color=COLOR); ax.invert_yaxis()
        ax.set_xlabel(md.FRIENDLY.get(y, y))
    else:
        bars = ax.bar(labels, df[y], color=COLOR)
        ax.set_ylabel(md.FRIENDLY.get(y, y))
        ax.set_xlabel(md.FRIENDLY.get(x, x))
    ax.bar_label(bars, padding=3, fmt="%g")
    ax.set_title(title, fontsize=11, loc="left", wrap=True)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
    return str(path)
