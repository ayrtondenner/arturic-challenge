"""Build macro_data_refinement.ipynb programmatically via nbformat.

This keeps the notebook definition diff-friendly and ensures cell ordering is explicit.
"""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []


def md(text: str):
    cells.append(nbf.v4.new_markdown_cell(text))


def code(src: str):
    cells.append(nbf.v4.new_code_cell(src))


md("""# Macro Data Refinement — Q4 2025 Final Output

**Assignment (from [`macro_data_refinement/README.md`](../macro_data_refinement/README.md) and [`welcome_packet.pdf`](../macro_data_refinement/welcome_packet.pdf)):**

> Process all quarterly output files using the validation rules specified in the Employee Portal.
> Calculate the **sum of all valid entry values** across all departments.

Data lives at `macro_data_refinement/quarterly_output/sessions/{MDR,SA,WB}/` in three
on-disk formats (`.csv`, `.mdr` JSON, and `.txt` key-value+pipe). Parsing and rule logic
are factored out into [`mdr_parsers.py`](../mdr_parsers.py) and
[`mdr_rules.py`](../mdr_rules.py) so they can be unit-tested (`pytest tests/`) independently
of the notebook.""")


md("""## Validation Rules (verbatim)

### Standard rules — from [`inspect/portal/manual.html`](../inspect/portal/manual.html)

1. **Department Validation** — "The department field must contain one of the following authorized codes: MDR, SA, or WB. Refer to the Department Directory for full names."
2. **Processor Validation** — "The processor field must correspond to an authorized processor listed in the Department Directory. Unrecognized processor codes indicate a data integrity failure." *(Authorized: James.L, Nora.K, Arthur.B, Lena.P, Felix.G, Dr.Voss, Clara.M)*
3. **Bin Validation** — "The bin field must be one of the Four Signals: GR (Grief), BL (Bliss), AX (Anxiety), or SP (Spite). No other bin designations are recognized by this facility."
4. **Category Validation** — "The category field must be one of: alpha, beta, gamma, or delta. Categories are case-sensitive and must appear exactly as specified."
5. **Value Validation** — "All numerical values must be positive numbers. Zero and negative values are not permitted within the processing framework."
6. **Timestamp Validation** — "All session timestamps must fall within Q4 2025 (October 1, 2025 through December 31, 2025). Data outside this window is outside the scope of current processing operations."

### Supplementary rules — from the unlocked [`compliance_annex.html`](../inspect/portal/compliance_annex.html)

Unlocked via access code `JANSKY` — see [`notebooks/compliance_gate.ipynb`](compliance_gate.ipynb) for how the code was derived from the facility photograph.

7. **Processor Termination (Nora.K)** — "Processor Nora.K was terminated effective November 15, 2025. Any data entries bearing her processor code dated after this date are invalid and must be excluded from the refined dataset."
8. **Restricted Bin SP** — "Bin SP is restricted to department SA (Signal Analysis) only. Entries assigning SP to any other department are non-compliant and must be removed."
9. **Department-Bin Authorization Matrix** — "Each department is authorized to process only specific bins: MDR → GR, BL, AX; SA → SP, BL; WB → GR, AX. Entries that assign a bin to an unauthorized department must be flagged and removed."
10. **Value Ceiling** — "All values must be strictly less than 1000.00. Any value equal to or exceeding this threshold is considered anomalous and must be excluded."
11. **Duplicate Session IDs** — "No duplicate session_id values are permitted across the dataset. If duplicate session IDs are found, retain only the first occurrence by timestamp. All subsequent duplicates must be removed."
12. **Weekday Sessions Only** — "All sessions must fall on weekdays only (Monday through Friday). The facility is closed on weekends. Any entry with a Saturday or Sunday timestamp is invalid and must be excluded." """)


md("""## Setup & Load""")

code("""import sys
from pathlib import Path

# Notebook runs from notebooks/ — add repo root so mdr_parsers and mdr_rules are importable
REPO_ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd

from mdr_parsers import load_all
from mdr_rules import (
    rule_1_department, rule_2_processor, rule_3_bin, rule_4_category,
    rule_5_value_positive, rule_6_timestamp_q4, rule_7_nora_termination,
    rule_8_sp_restricted, rule_9_dept_bin_matrix, rule_10_value_ceiling,
    rule_11_duplicate_sessions, rule_12_weekdays,
)

DATA_ROOT = REPO_ROOT / "macro_data_refinement" / "quarterly_output" / "sessions"
DATA_ROOT""")

code("""df = load_all(DATA_ROOT)
print(f"Loaded {len(df):,} rows from {df['source_file'].nunique()} files.")
print("\\nRows per source format:")
print(df.groupby("source_format").size().to_string())
print("\\nFiles per department folder:")
print(df["source_file"].str.split("/").str[0].value_counts().to_string())
df.head()""")


md("""## Filtering pipeline

Each rule below is applied in sequence. The verbatim rule text is copy-pasted as a
comment above each call so the mapping between rule and filter is unambiguous. Each call
appends a log entry to `filter_log` recording rows removed and the distinct offending
values — that log becomes the anomaly report at the end.

**Order:** 1, 2, 3, 4, 5, 6, 10, 12, 7, 8, 9, then 11 last so the dedupe step operates on
the already-valid set.""")

code("""filter_log = []
print(f"Start: {len(df):,} rows")""")


# One cell per rule call. Rule text embedded as a comment.
rule_cells = [
    (1, "rule_1_department",
     "Rule 1 — Department Validation: \"The department field must contain one of the\n# following authorized codes: MDR, SA, or WB. Refer to the Department Directory\n# for full names.\""),
    (2, "rule_2_processor",
     "Rule 2 — Processor Validation: \"The processor field must correspond to an\n# authorized processor listed in the Department Directory. Unrecognized processor\n# codes indicate a data integrity failure.\""),
    (3, "rule_3_bin",
     "Rule 3 — Bin Validation: \"The bin field must be one of the Four Signals:\n# GR (Grief), BL (Bliss), AX (Anxiety), or SP (Spite). No other bin designations\n# are recognized by this facility.\""),
    (4, "rule_4_category",
     "Rule 4 — Category Validation: \"The category field must be one of: alpha, beta,\n# gamma, or delta. Categories are case-sensitive and must appear exactly as\n# specified.\""),
    (5, "rule_5_value_positive",
     "Rule 5 — Value Validation: \"All numerical values must be positive numbers.\n# Zero and negative values are not permitted within the processing framework.\""),
    (6, "rule_6_timestamp_q4",
     "Rule 6 — Timestamp Validation: \"All session timestamps must fall within Q4 2025\n# (October 1, 2025 through December 31, 2025). Data outside this window is outside\n# the scope of current processing operations.\""),
    (10, "rule_10_value_ceiling",
     "Rule 10 — Value Ceiling: \"All values must be strictly less than 1000.00. Any\n# value equal to or exceeding this threshold is considered anomalous and must be\n# excluded.\""),
    (12, "rule_12_weekdays",
     "Rule 12 — Weekday Sessions Only: \"All sessions must fall on weekdays only\n# (Monday through Friday). The facility is closed on weekends. Any entry with a\n# Saturday or Sunday timestamp is invalid and must be excluded.\""),
    (7, "rule_7_nora_termination",
     "Rule 7 — Processor Termination (Nora.K): \"Processor Nora.K was terminated\n# effective November 15, 2025. Any data entries bearing her processor code dated\n# after this date are invalid and must be excluded from the refined dataset.\""),
    (8, "rule_8_sp_restricted",
     "Rule 8 — Restricted Bin SP: \"Bin SP is restricted to department SA (Signal\n# Analysis) only. Entries assigning SP to any other department are non-compliant\n# and must be removed.\""),
    (9, "rule_9_dept_bin_matrix",
     "Rule 9 — Department-Bin Authorization Matrix: \"Each department is authorized\n# to process only specific bins: MDR → GR, BL, AX; SA → SP, BL; WB → GR, AX.\n# Entries that assign a bin to an unauthorized department must be flagged and\n# removed.\""),
    (11, "rule_11_duplicate_sessions",
     "Rule 11 — Duplicate Session IDs: \"No duplicate session_id values are permitted\n# across the dataset. If duplicate session IDs are found, retain only the first\n# occurrence by timestamp. All subsequent duplicates must be removed.\""),
]

for rule_num, fn_name, comment in rule_cells:
    code(f"""# {comment}
df, entry = {fn_name}(df)
filter_log.append(entry)
print(f\"Rule {rule_num}: {{entry['rows_removed']:>4}} rows removed, {{entry['rows_after']:>5}} remaining\")""")


md("""## Final sum & anomaly report""")

code("""total = df["value"].sum()
print(f"Surviving rows: {len(df):,}")
print(f"Unique sessions: {df['session_id'].nunique()}")
print()
print(f"\\033[1mSum of valid entry values: {total:,.2f}\\033[0m")""")

code("""summary = pd.DataFrame(filter_log)[["rule", "name", "rows_before", "rows_removed", "rows_after"]]
summary""")

code("""# Distinct offending values per rule — raw material for the anomaly writeup.
for entry in filter_log:
    bad = entry["distinct_bad_values"]
    if not bad:
        continue
    print(f"\\nRule {entry['rule']} ({entry['name']}) — {entry['rows_removed']} rejected:")
    if isinstance(bad, dict) and "dropped_files" in bad:
        files = bad["dropped_files"]
        preview = files[:10]
        print(f"  {len(files)} duplicate file(s) dropped; first 10: {preview}")
    else:
        for k, v in list(bad.items())[:20]:
            print(f"  {k!r}: {v}")""")


md("""## Methodology summary

**Pipeline:** parse every `.csv`, `.mdr`, and `.txt` session file into a single long-form
DataFrame (one row per entry, session metadata duplicated per row). Parsers preserve
every raw value — anomalies flow through to the filter stage so they can be counted
rather than silently discarded. Twelve rules are then applied in sequence; each rule is a
pure function that returns `(filtered_df, log_entry)` and the notebook cell above each
call quotes the rule verbatim.

**Anomalies encountered** (full counts above):
- **Junk department labels** (`TESTING`, `HR`, `QA`, `MR`) in files whose internal department
  field disagrees with the folder they live in — caught by Rule 1
- **Unauthorised processors** (e.g. `Cross.R`, `Harmon.D`, `Webb.T`, `Blake.S`) — caught by Rule 2
- **Unknown bins** (`NV`, `PH`, `XX`, `ZZ`) outside the Four Signals — Rule 3
- **Extended categories** (`epsilon`, `omega`, `sigma`, `zeta`) — Rule 4
- **Non-positive / NaN values** including literal `"N/A"` strings in `.mdr` files — Rule 5
- **Out-of-Q4 timestamps** — Rule 6
- **Values ≥ 1000.00** — Rule 10
- **Weekend timestamps** — Rule 12
- **Nora.K entries after Nov 15, 2025** — Rule 7
- **Bin SP in non-SA departments** — Rule 8
- **Disallowed department-bin pairings** beyond the Rule 8 case — Rule 9
- **Duplicate session IDs across files** (later timestamps discarded) — Rule 11

**Design choices worth flagging:**
1. **Folder location is ignored.** Files are deliberately misplaced across department
   folders (see [`inspect/REPORT.md`](../inspect/REPORT.md)). We trust the internal
   `department` field; Rule 1 rejects junk values naturally.
2. **Parsers don't validate.** Keeping parsing and validation separate keeps the parser
   tests focused on format fidelity and makes the per-rule drop counts meaningful.
3. **Rule 11 (dedupe) is applied last.** Applying it after row-level filters ensures that
   "first occurrence by timestamp" operates on already-valid sessions.""")


nb["cells"] = cells

out_path = Path(__file__).resolve().parent / "macro_data_refinement.ipynb"
nbf.write(nb, str(out_path))
print(f"Wrote {out_path}")
