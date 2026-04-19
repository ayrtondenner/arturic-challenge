import math

import pandas as pd
import pytest

from mdr_rules import (
    rule_1_department,
    rule_2_processor,
    rule_3_bin,
    rule_4_category,
    rule_5_value_positive,
    rule_6_timestamp_q4,
    rule_7_nora_termination,
    rule_8_sp_restricted,
    rule_9_dept_bin_matrix,
    rule_10_value_ceiling,
    rule_11_duplicate_sessions,
    rule_12_weekdays,
)


def _row(**over):
    """Valid baseline row; override fields per test."""
    base = dict(
        session_id="MDR-0001",
        processor="Nora.K",
        department="MDR",
        timestamp=pd.Timestamp("2025-10-06 10:00:00"),  # Monday in Q4
        ref="GR-X1",
        bin="GR",
        value=100.0,
        category="alpha",
        source_file="MDR/MDR-0001.mdr",
        source_format="mdr",
    )
    base.update(over)
    return base


def _df(*rows):
    return pd.DataFrame(list(rows))


# ---- Rule 1 ----

def test_rule_1_keeps_authorized_departments():
    df = _df(_row(department="MDR"), _row(department="SA"), _row(department="WB"))
    out, log = rule_1_department(df)
    assert len(out) == 3
    assert log["rows_removed"] == 0


def test_rule_1_drops_junk_departments():
    df = _df(
        _row(department="MDR"),
        _row(department="TESTING"),
        _row(department="HR"),
        _row(department="QA"),
        _row(department="MR"),
    )
    out, log = rule_1_department(df)
    assert len(out) == 1
    assert log["distinct_bad_values"] == {"TESTING": 1, "HR": 1, "QA": 1, "MR": 1}


# ---- Rule 2 ----

def test_rule_2_rejects_unknown_processor():
    df = _df(
        _row(processor="Nora.K"),
        _row(processor="Cross.R"),
        _row(processor="Webb.T"),
    )
    out, log = rule_2_processor(df)
    assert len(out) == 1
    assert set(log["distinct_bad_values"]) == {"Cross.R", "Webb.T"}


# ---- Rule 3 ----

def test_rule_3_rejects_unknown_bins():
    df = _df(_row(bin="GR"), _row(bin="NV"), _row(bin="XX"), _row(bin="ZZ"), _row(bin="PH"))
    out, _ = rule_3_bin(df)
    assert len(out) == 1


# ---- Rule 4 (case-sensitive) ----

def test_rule_4_rejects_extended_categories():
    df = _df(
        _row(category="alpha"),
        _row(category="epsilon"),
        _row(category="omega"),
        _row(category="sigma"),
        _row(category="zeta"),
    )
    out, _ = rule_4_category(df)
    assert len(out) == 1


def test_rule_4_is_case_sensitive():
    df = _df(_row(category="alpha"), _row(category="Alpha"), _row(category="ALPHA"))
    out, _ = rule_4_category(df)
    assert len(out) == 1


# ---- Rule 5 ----

def test_rule_5_rejects_zero_negative_and_nan():
    df = _df(
        _row(value=10.0),
        _row(value=0.0),
        _row(value=-1.5),
        _row(value=math.nan),
    )
    out, _ = rule_5_value_positive(df)
    assert len(out) == 1
    assert out.iloc[0]["value"] == 10.0


# ---- Rule 6 boundaries ----

def test_rule_6_q4_boundaries():
    df = _df(
        _row(timestamp=pd.Timestamp("2025-09-30 23:59:59")),  # out
        _row(timestamp=pd.Timestamp("2025-10-01 00:00:00")),  # in
        _row(timestamp=pd.Timestamp("2025-12-31 23:59:59")),  # in
        _row(timestamp=pd.Timestamp("2026-01-01 00:00:00")),  # out
    )
    out, log = rule_6_timestamp_q4(df)
    assert log["rows_after"] == 2


# ---- Rule 7 Nora.K termination ----

def test_rule_7_nora_kept_on_or_before_nov15():
    df = _df(
        _row(processor="Nora.K", timestamp=pd.Timestamp("2025-11-15 23:59:59")),
        _row(processor="Nora.K", timestamp=pd.Timestamp("2025-11-16 00:00:00")),
        _row(processor="James.L", timestamp=pd.Timestamp("2025-12-01 10:00:00")),
    )
    out, log = rule_7_nora_termination(df)
    assert log["rows_after"] == 2
    assert log["rows_removed"] == 1


# ---- Rule 8 SP restricted ----

def test_rule_8_sp_only_in_sa():
    df = _df(
        _row(bin="SP", department="SA"),
        _row(bin="SP", department="MDR"),
        _row(bin="SP", department="WB"),
        _row(bin="BL", department="MDR"),
    )
    out, log = rule_8_sp_restricted(df)
    assert log["rows_after"] == 2


# ---- Rule 9 dept/bin matrix ----

def test_rule_9_dept_bin_matrix():
    df = _df(
        _row(department="MDR", bin="GR"),
        _row(department="MDR", bin="SP"),  # bad
        _row(department="SA", bin="SP"),
        _row(department="SA", bin="GR"),  # bad
        _row(department="WB", bin="AX"),
        _row(department="WB", bin="BL"),  # bad
    )
    out, log = rule_9_dept_bin_matrix(df)
    assert log["rows_after"] == 3


# ---- Rule 10 value ceiling ----

def test_rule_10_strictly_less_than_1000():
    df = _df(_row(value=999.99), _row(value=1000.00), _row(value=1000.01), _row(value=4968.6))
    out, log = rule_10_value_ceiling(df)
    assert log["rows_after"] == 1
    assert out.iloc[0]["value"] == 999.99


# ---- Rule 11 duplicate sessions ----

def test_rule_11_keeps_earliest_timestamp():
    df = _df(
        _row(session_id="SA-0001", source_file="SA/A.csv",
             timestamp=pd.Timestamp("2025-10-06 10:00:00"), ref="r1"),
        _row(session_id="SA-0001", source_file="SA/A.csv",
             timestamp=pd.Timestamp("2025-10-06 10:00:00"), ref="r2"),
        _row(session_id="SA-0001", source_file="SA/B.csv",
             timestamp=pd.Timestamp("2025-10-07 10:00:00"), ref="r3"),
        _row(session_id="SA-0002", source_file="SA/C.csv",
             timestamp=pd.Timestamp("2025-10-08 10:00:00"), ref="r4"),
    )
    out, log = rule_11_duplicate_sessions(df)
    assert set(out["ref"]) == {"r1", "r2", "r4"}
    assert log["rows_removed"] == 1


# ---- Rule 12 weekdays ----

def test_rule_12_weekends_dropped():
    df = _df(
        _row(timestamp=pd.Timestamp("2025-10-04 10:00:00")),  # Saturday
        _row(timestamp=pd.Timestamp("2025-10-05 10:00:00")),  # Sunday
        _row(timestamp=pd.Timestamp("2025-10-06 10:00:00")),  # Monday
        _row(timestamp=pd.Timestamp("2025-10-10 10:00:00")),  # Friday
    )
    out, log = rule_12_weekdays(df)
    assert log["rows_after"] == 2


# ---- Integration ----

def test_full_rule_stack_sum():
    df = _df(
        _row(value=100.0),                                                        # valid
        _row(value=200.0, processor="James.L"),                                   # valid
        _row(value=-50.0),                                                        # Rule 5
        _row(value=1200.0),                                                       # Rule 10
        _row(department="TESTING"),                                               # Rule 1
        _row(bin="XX"),                                                           # Rule 3
        _row(category="epsilon"),                                                 # Rule 4
        _row(timestamp=pd.Timestamp("2026-01-02 10:00:00")),                      # Rule 6
        _row(timestamp=pd.Timestamp("2025-10-05 10:00:00")),                      # Rule 12 (Sunday)
        _row(processor="Nora.K", timestamp=pd.Timestamp("2025-11-20 10:00:00")),  # Rule 7
        _row(bin="SP", department="MDR"),                                         # Rule 8/9
        _row(department="WB", bin="BL"),                                          # Rule 9
    )
    for fn in [
        rule_1_department, rule_2_processor, rule_3_bin, rule_4_category,
        rule_5_value_positive, rule_6_timestamp_q4, rule_10_value_ceiling,
        rule_12_weekdays, rule_7_nora_termination, rule_8_sp_restricted,
        rule_9_dept_bin_matrix, rule_11_duplicate_sessions,
    ]:
        df, _ = fn(df)
    assert df["value"].sum() == pytest.approx(300.0)
