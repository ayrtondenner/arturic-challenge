"""Validation rules for the Arturic Industries Macro Data Refinement challenge.

Twelve rules: six Standard rules from inspect/portal/manual.html and six Supplementary rules
from the unlocked compliance annex at inspect/portal/compliance_annex.html. Each rule is a pure
function `(df) -> (filtered_df, log_entry_dict)`. The verbatim rule text is preserved in each
docstring so the module itself documents what it enforces.

log_entry_dict schema:
    {
        "rule": int,                      # rule number
        "name": str,                      # short name
        "rows_before": int,
        "rows_removed": int,
        "rows_after": int,
        "distinct_bad_values": dict,      # offending value counts (per-rule semantics)
    }
"""
from __future__ import annotations

import pandas as pd

AUTHORIZED_DEPARTMENTS = {"MDR", "SA", "WB"}
AUTHORIZED_PROCESSORS = {
    "James.L", "Nora.K", "Arthur.B", "Lena.P", "Felix.G", "Dr.Voss", "Clara.M",
}
VALID_BINS = {"GR", "BL", "AX", "SP"}
VALID_CATEGORIES = {"alpha", "beta", "gamma", "delta"}  # case-sensitive
Q4_START = pd.Timestamp("2025-10-01 00:00:00")
Q4_END = pd.Timestamp("2025-12-31 23:59:59")
NORA_LAST_VALID_DAY = pd.Timestamp("2025-11-15 23:59:59")
VALUE_CEILING = 1000.00
DEPT_BIN_MATRIX = {
    ("MDR", "GR"), ("MDR", "BL"), ("MDR", "AX"),
    ("SA",  "SP"), ("SA",  "BL"),
    ("WB",  "GR"), ("WB",  "AX"),
}


def _apply_mask(df: pd.DataFrame, mask: pd.Series, rule: int, name: str,
                bad_column: str) -> tuple[pd.DataFrame, dict]:
    """Filter *df* by a boolean *mask* and return the surviving rows plus an audit log entry.

    Args:
        df: Input DataFrame to filter.
        mask: Boolean Series aligned with *df* — ``True`` keeps the row.
        rule: Numeric rule identifier for the log entry.
        name: Short human-readable rule name.
        bad_column: Column to inspect on rejected rows; its value counts are
            recorded in ``distinct_bad_values`` for diagnostics.

    Returns:
        A tuple of (filtered DataFrame copy, log entry dict).
    """
    before = len(df)
    rejected = df.loc[~mask]
    bad_values = rejected[bad_column]
    entry = {
        "rule": rule,
        "name": name,
        "rows_before": before,
        "rows_removed": int((~mask).sum()),
        "rows_after": int(mask.sum()),
        "distinct_bad_values": bad_values.value_counts(dropna=False).to_dict(),
    }
    return df[mask].copy(), entry


def rule_1_department(df):
    """Rule 1 — Department Validation: "The department field must contain one of the following
    authorized codes: MDR, SA, or WB. Refer to the Department Directory for full names." """
    mask = df["department"].isin(AUTHORIZED_DEPARTMENTS)
    return _apply_mask(df, mask, 1, "department", "department")


def rule_2_processor(df):
    """Rule 2 — Processor Validation: "The processor field must correspond to an authorized
    processor listed in the Department Directory. Unrecognized processor codes indicate a data
    integrity failure." """
    mask = df["processor"].isin(AUTHORIZED_PROCESSORS)
    return _apply_mask(df, mask, 2, "processor", "processor")


def rule_3_bin(df):
    """Rule 3 — Bin Validation: "The bin field must be one of the Four Signals: GR (Grief),
    BL (Bliss), AX (Anxiety), or SP (Spite). No other bin designations are recognized by this
    facility." """
    mask = df["bin"].isin(VALID_BINS)
    return _apply_mask(df, mask, 3, "bin", "bin")


def rule_4_category(df):
    """Rule 4 — Category Validation: "The category field must be one of: alpha, beta, gamma,
    or delta. Categories are case-sensitive and must appear exactly as specified." """
    mask = df["category"].isin(VALID_CATEGORIES)
    return _apply_mask(df, mask, 4, "category", "category")


def rule_5_value_positive(df):
    """Rule 5 — Value Validation: "All numerical values must be positive numbers. Zero and
    negative values are not permitted within the processing framework." """
    mask = df["value"] > 0
    return _apply_mask(df, mask, 5, "value_positive", "value")


def rule_6_timestamp_q4(df):
    """Rule 6 — Timestamp Validation: "All session timestamps must fall within Q4 2025
    (October 1, 2025 through December 31, 2025). Data outside this window is outside the scope
    of current processing operations." """
    mask = df["timestamp"].between(Q4_START, Q4_END, inclusive="both")
    return _apply_mask(df, mask, 6, "timestamp_q4", "timestamp")


def rule_7_nora_termination(df):
    """Rule 7 — Processor Termination (Nora.K): "Processor Nora.K was terminated effective
    November 15, 2025. Any data entries bearing her processor code dated after this date are
    invalid and must be excluded from the refined dataset." """
    mask = ~((df["processor"] == "Nora.K") & (df["timestamp"] > NORA_LAST_VALID_DAY))
    return _apply_mask(df, mask, 7, "nora_termination", "timestamp")


def rule_8_sp_restricted(df):
    """Rule 8 — Restricted Bin SP: "Bin SP is restricted to department SA (Signal Analysis)
    only. Entries assigning SP to any other department are non-compliant and must be removed." """
    mask = ~((df["bin"] == "SP") & (df["department"] != "SA"))
    return _apply_mask(df, mask, 8, "sp_restricted", "department")


def rule_9_dept_bin_matrix(df):
    """Rule 9 — Department-Bin Authorization Matrix: "Each department is authorized to process
    only specific bins: MDR → GR, BL, AX; SA → SP, BL; WB → GR, AX. Entries that assign a bin
    to an unauthorized department must be flagged and removed." """
    # Pair each row's (department, bin) so we can check against the allowed matrix
    pairs = list(zip(df["department"], df["bin"]))
    # True when the department/bin combination is authorized
    mask = pd.Series([pair in DEPT_BIN_MATRIX for pair in pairs], index=df.index)

    before = len(df)
    rejected = df.loc[~mask]

    # Build a frequency count of the bad dept/bin combos (e.g. "WB/SP": 3)
    bad_pairs = list(zip(rejected["department"], rejected["bin"]))
    counts: dict[str, int] = {}
    for pair in bad_pairs:
        key = f"{pair[0]}/{pair[1]}"
        counts[key] = counts.get(key, 0) + 1

    entry = {
        "rule": 9,
        "name": "dept_bin_matrix",
        "rows_before": before,
        "rows_removed": int((~mask).sum()),
        "rows_after": int(mask.sum()),
        "distinct_bad_values": counts,
    }
    return df[mask].copy(), entry


def rule_10_value_ceiling(df):
    """Rule 10 — Value Ceiling: "All values must be strictly less than 1000.00. Any value equal
    to or exceeding this threshold is considered anomalous and must be excluded." """
    mask = df["value"] < VALUE_CEILING
    return _apply_mask(df, mask, 10, "value_ceiling", "value")


def rule_11_duplicate_sessions(df):
    """Rule 11 — Duplicate Session IDs: "No duplicate session_id values are permitted across
    the dataset. If duplicate session IDs are found, retain only the first occurrence by
    timestamp. All subsequent duplicates must be removed." """
    before = len(df)

    # Collapse to one row per source file, capturing its session_id and
    # earliest timestamp so we can decide which file "owns" each session.
    per_file = (
        df.groupby("source_file")
          .agg(session_id=("session_id", "first"),
               timestamp=("timestamp", "min"))
          .reset_index()
          # Sort chronologically (then by name as tiebreaker) so that
          # keep="first" below retains the earliest file per session_id.
          .sort_values(["timestamp", "source_file"])
          .drop_duplicates("session_id", keep="first")
    )

    # Determine which whole files survive vs. get dropped
    kept_files = set(per_file["source_file"])
    dropped_files = sorted(set(df["source_file"]) - kept_files)

    # Filter original rows — all rows from a dropped file are removed
    kept = df[df["source_file"].isin(kept_files)].copy()

    entry = {
        "rule": 11,
        "name": "duplicate_sessions",
        "rows_before": before,
        "rows_removed": before - len(kept),
        "rows_after": len(kept),
        "distinct_bad_values": {"dropped_files": dropped_files},
    }
    return kept, entry


def rule_12_weekdays(df):
    """Rule 12 — Weekday Sessions Only: "All sessions must fall on weekdays only (Monday through
    Friday). The facility is closed on weekends. Any entry with a Saturday or Sunday timestamp
    is invalid and must be excluded." """
    mask = df["timestamp"].dt.dayofweek < 5
    return _apply_mask(df, mask, 12, "weekdays", "timestamp")


ALL_RULES = [
    rule_1_department, rule_2_processor, rule_3_bin, rule_4_category,
    rule_5_value_positive, rule_6_timestamp_q4, rule_10_value_ceiling,
    rule_12_weekdays, rule_7_nora_termination, rule_8_sp_restricted,
    rule_9_dept_bin_matrix, rule_11_duplicate_sessions,
]
