# Arturic — Macro Data Refinement Challenge

Solution for the Arturic Industries *Macro Data Refinement* challenge: compute the Q4 2025 final output sum by parsing 415 session files across three formats (`.csv`, `.mdr`, `.txt`) and applying 12 validation rules.

> **Start here:** [logbook.md](logbook.md) is a **manually written** file that describes our step-by-step process of working on this challenge until solving it — from the initial security audit, through the hidden-page puzzle, to the final filtered sum. It is the narrative companion to this README.

---

## Security note

The challenge bundle (PDF, PNG, HTML portal, 415 data files) was audited before any code in it was executed. The report — no malicious content found, overall risk **LOW** — is at [inspect/REPORT.md](inspect/REPORT.md). A Docker container config is provided in [.devcontainer/](.devcontainer/) for isolated re-runs.

## Final result

**Sum of valid entry values: `1,023,118.20`**

| | |
|---|---|
| Input files | 415 (247 `.mdr`, 100 `.csv`, 51 `.txt`) |
| Input rows | 5,319 |
| Surviving rows | 4,005 |
| Unique sessions (after dedupe) | 325 |
| Anomalies filtered | 1,314 (~24.7%) |
| Test suite | 21/21 passing |

The end-to-end calculation is in [notebooks/macro_data_refinement.ipynb](notebooks/macro_data_refinement.ipynb).

---

## Methodology (~400 words)

The pipeline has three strictly separated layers: **parse → validate → orchestrate**.

**Parsing.** [mdr_parsers.py](mdr_parsers.py) exposes one parser per on-disk format — `parse_csv`, `parse_mdr` (JSON), and `parse_txt` (key-value header + pipe-delimited body) — plus a `load_all(root)` that walks the data tree and emits a single long-form `DataFrame` with the unified schema `(session_id, processor, department, timestamp, ref, bin, value, category, source_file, source_format)`. Critically, **parsers never filter**: they coerce types (including `pd.to_datetime(format="mixed")` to bridge the ISO-8601 and space-separated timestamp variants) and normalize column names, but raw anomalies flow through unchanged so the rule layer can count them. Literal `"N/A"` strings in `.mdr` value fields, for example, become `NaN` and are caught later by Rule 5, not silently dropped during parsing.

**Validation.** [mdr_rules.py](mdr_rules.py) implements each of the 12 rules as a pure function `(df) -> (filtered_df, log_entry)`. The verbatim rule text (quoted from the Employee Portal manual and compliance annex) is pasted into the notebook cell above each call, so the mapping from spec to code is auditable by reading one screen. Each `log_entry` records `rows_before`, `rows_removed`, `rows_after`, and the distinct offending values — this log drives the anomaly report at the end of the notebook.

**Rule order is deliberate: 1, 2, 3, 4, 5, 6, 10, 12, 7, 8, 9, then 11 last.** Rule 11 (dedupe session IDs, retaining the earliest timestamp) runs last so that "first occurrence" operates on an already-valid set; otherwise an invalid early record could suppress a valid later one.

**Anomalies encountered** (rows removed by each rule): junk department labels like `HR`/`TESTING`/`QA`/`MR` (197), unauthorized processors `Cross.R`/`Harmon.D`/`Webb.T`/`Blake.S` (152), unknown bins `NV`/`PH`/`XX`/`ZZ` (55), extended categories `epsilon`/`omega`/`sigma`/`zeta` (67), non-positive or NaN values including literal `"N/A"` (95), out-of-Q4 timestamps (143), values ≥ 1000.00 (62), weekend entries (123), Nora.K entries after her 2025-11-15 termination (107), bin `SP` used outside department `SA` (165), and duplicate session IDs across files (148).

**Testing.** 21 pytest tests cover parser schema/shape fidelity and every rule's boundary cases, plus a full-pipeline integration test that runs the entire 12-rule stack against synthetic data containing one violation per rule.

---

## The 12 validation rules

### Standard rules (public — from the Employee Portal manual, [`inspect/portal/manual.html`](inspect/portal/manual.html))

1. **Department Validation** — "The department field must contain one of the following authorized codes: MDR, SA, or WB. Refer to the Department Directory for full names."
2. **Processor Validation** — "The processor field must correspond to an authorized processor listed in the Department Directory. Unrecognized processor codes indicate a data integrity failure." *(Authorized: James.L, Nora.K, Arthur.B, Lena.P, Felix.G, Dr.Voss, Clara.M)*
3. **Bin Validation** — "The bin field must be one of the Four Signals: GR (Grief), BL (Bliss), AX (Anxiety), or SP (Spite). No other bin designations are recognized by this facility."
4. **Category Validation** — "The category field must be one of: alpha, beta, gamma, or delta. Categories are case-sensitive and must appear exactly as specified."
5. **Value Validation** — "All numerical values must be positive numbers. Zero and negative values are not permitted within the processing framework."
6. **Timestamp Validation** — "All session timestamps must fall within Q4 2025 (October 1, 2025 through December 31, 2025). Data outside this window is outside the scope of current processing operations."

### Supplementary rules (secret — from [`inspect/portal/compliance_annex.html`](inspect/portal/compliance_annex.html))

The compliance annex is gated behind a SHA-256 access-code check in the Employee Portal. The access code is `JANSKY`, derived from GPS EXIF in `macro_data_refinement/facility_exterior.png` (Bell Labs Holmdel, NJ → Karl Jansky, the radio-astronomy pioneer). The full derivation is in [notebooks/compliance_gate.ipynb](notebooks/compliance_gate.ipynb).

7. **Processor Termination (Nora.K)** — "Processor Nora.K was terminated effective November 15, 2025. Any data entries bearing her processor code dated after this date are invalid and must be excluded from the refined dataset."
8. **Restricted Bin SP** — "Bin SP is restricted to department SA (Signal Analysis) only. Entries assigning SP to any other department are non-compliant and must be removed."
9. **Department-Bin Authorization Matrix** — "Each department is authorized to process only specific bins: MDR → GR, BL, AX; SA → SP, BL; WB → GR, AX. Entries that assign a bin to an unauthorized department must be flagged and removed."
10. **Value Ceiling** — "All values must be strictly less than 1000.00. Any value equal to or exceeding this threshold is considered anomalous and must be excluded."
11. **Duplicate Session IDs** — "No duplicate session_id values are permitted across the dataset. If duplicate session IDs are found, retain only the first occurrence by timestamp. All subsequent duplicates must be removed."
12. **Weekday Sessions Only** — "All sessions must fall on weekdays only (Monday through Friday). The facility is closed on weekends. Any entry with a Saturday or Sunday timestamp is invalid and must be excluded."

### ⚠️ Scope warning — misplaced files

The data files are **deliberately misplaced** across department folders — e.g. `WB-*.txt` files live inside `SA/`, `MDR-*.mdr` files live inside `WB/`, etc. **Since no rule in the public manual nor in the compliance annex addresses filename-vs-folder mismatches, we did not enforce any filter based on that.** We applied *only* what was strictly specified as a rule. Our parsing trusts the internal `department` field on each record; Rule 1 naturally rejects records whose internal department is junk (`HR`, `TESTING`, `QA`, `MR`), and the remaining "misplaced" files simply contribute their valid rows regardless of which physical folder they sit in.

See [logbook.md](logbook.md) (entry at line 182) and the methodology cells at the bottom of [notebooks/macro_data_refinement.ipynb](notebooks/macro_data_refinement.ipynb) (cells 26–28 in the rendered notebook) for the full reasoning.

---

## Project structure

```
arturic-challenge/
├── macro_data_refinement/         ← original challenge bundle (data, welcome packet, facility photo)
│   ├── README.md                    the assignment
│   ├── welcome_packet.pdf           orientation document with portal QR code
│   ├── facility_exterior.png        photo with GPS EXIF (access-code clue)
│   └── quarterly_output/sessions/   415 data files across MDR/, SA/, WB/
├── logbook.md                     ← hand-written process log — start here
├── mdr_parsers.py                   .csv / .mdr / .txt parsers + load_all()
├── mdr_rules.py                     12 validation rules + ALL_RULES list
├── notebooks/
│   ├── macro_data_refinement.ipynb  ← main solution notebook (generated)
│   ├── build_notebook.py              builds the notebook from source (edit this, not the .ipynb)
│   └── compliance_gate.ipynb          access-code puzzle workings
├── tests/
│   ├── test_mdr_parsers.py            parser schema/shape tests
│   └── test_mdr_rules.py              one test per rule + full-stack integration test
├── inspect/                       ← security-audit artifacts
│   ├── REPORT.md                      audit summary (overall risk: LOW)
│   ├── prompt.md                      audit instructions
│   └── portal/                        fetched Employee Portal HTML (incl. compliance_annex.html)
├── conftest.py                      pytest configuration
├── requirements.txt                 Python dependencies
├── .devcontainer/                   Dockerized isolated-testing environment
├── CLAUDE.md                        guidance for Claude Code sessions
└── README.md                        this file
```

Key files worth opening first:

- [logbook.md](logbook.md) — narrative of the whole effort.
- [notebooks/macro_data_refinement.ipynb](notebooks/macro_data_refinement.ipynb) — the executed solution and final sum.
- [notebooks/build_notebook.py](notebooks/build_notebook.py) — **edit this, not the `.ipynb`**. The notebook is programmatically generated via `nbformat` to keep it diff-friendly.
- [mdr_parsers.py](mdr_parsers.py) / [mdr_rules.py](mdr_rules.py) — unit-testable parsers and rules.
- [inspect/REPORT.md](inspect/REPORT.md) — security audit of the challenge bundle (performed before any code in it was run).

---

## Tests

**21/21 passing.** Run with:

```bash
python -m pytest tests/ -v
```

- [tests/test_mdr_parsers.py](tests/test_mdr_parsers.py) — one test per format parser plus schema/shape checks (`parse_csv`, `parse_mdr`, `parse_txt`, and `load_all`).
- [tests/test_mdr_rules.py](tests/test_mdr_rules.py) — one test per rule (including boundary cases such as `value == 1000.00`, timestamps at Q4 edges, weekday/weekend transitions, and Nora.K's exact termination day), plus a full-pipeline integration test that runs the entire 12-rule stack against synthetic data containing one violation per rule.

---

## Getting started

```bash
pip install -r requirements.txt           # jupyter, notebook, pandas, ipykernel, pillow, pytest
python notebooks/build_notebook.py        # (re)generate macro_data_refinement.ipynb
python -m pytest tests/ -v                # 21 tests

# Run the full pipeline end-to-end:
jupyter nbconvert --to notebook --execute notebooks/macro_data_refinement.ipynb --inplace
```

Or just open `notebooks/macro_data_refinement.ipynb` in Jupyter/VS Code and run all cells.

---

## Claude Code plugins used

The solution was built with Claude Code, using the following plugins (enabled in [.claude/settings.json](.claude/settings.json)):

- **[Superpowers](https://claude.com/plugins/superpowers)** — skills framework that drove the TDD workflow, systematic debugging, and planning discipline used throughout this challenge (especially for the access-code puzzle and the rule-by-rule TDD loop).
- **[Feature Dev](https://claude.com/plugins/feature-dev)** — `/feature-dev` guided workflow with `code-explorer`, `code-architect`, and `code-reviewer` agents, used to design the parse→validate→orchestrate architecture.
- **[Code Review](https://claude.com/plugins/code-review)** — `/review` and `/security-review` commands, used to sanity-check rule implementations and the security audit.
- **[Code Simplifier](https://claude.com/plugins/code-simplifier)** — `/simplify` command for tightening parser and rule code after the green-test pass.
- **[Remember](https://claude.com/plugins/remember)** — continuous memory across sessions, which is how the [logbook.md](logbook.md) narrative stayed coherent across multiple days of work.

---