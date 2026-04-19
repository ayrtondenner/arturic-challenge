"""Format-specific parsers + unified loader for the Arturic Industries quarterly_output data.

Three on-disk formats (see inspect/REPORT.md for the full analysis):
  - .csv  : header row + comma-separated rows, one entry per row, timestamp is ISO 8601 with T
  - .mdr  : one JSON object per file with {session_id, processor, department, timestamp, entries[]}
  - .txt  : KEY:value header block + --- separator + `REF: x | BIN: y | READING: z | TYPE: w` body;
            timestamp is space-separated (not ISO 8601)

Parsers never validate or filter — they only read and normalise to a unified schema so the
filter stage in mdr_rules.py sees every raw anomaly and can count it.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import pandas as pd

UNIFIED_COLUMNS = [
    "session_id", "processor", "department", "timestamp",
    "ref", "bin", "value", "category", "source_file", "source_format",
]


def _to_float(raw) -> float:
    """Coerce a raw value to float, returning NaN for non-numeric sentinels like 'N/A'."""
    if raw is None:
        return math.nan
    try:
        return float(raw)
    except (TypeError, ValueError):
        return math.nan


def parse_csv(path: Path) -> list[dict]:
    """Parse a `.csv` session file. Renames output_metric→value, classification→category."""
    rel = _relative(path)
    rows: list[dict] = []
    with path.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({
                "session_id":    r["session_id"],
                "processor":     r["processor"],
                "department":    r["department"],
                "timestamp":     r["timestamp"],
                "ref":           r["ref"],
                "bin":           r["bin"],
                "value":         _to_float(r["output_metric"]),
                "category":      r["classification"],
                "source_file":   rel,
                "source_format": "csv",
            })
    return rows


def parse_mdr(path: Path) -> list[dict]:
    """Parse a `.mdr` session file (single JSON object with an entries array)."""
    rel = _relative(path)
    obj = json.loads(path.read_text(encoding="utf-8"))
    meta = {
        "session_id": obj["session_id"],
        "processor":  obj["processor"],
        "department": obj["department"],
        "timestamp":  obj["timestamp"],
    }
    return [
        {
            **meta,
            "ref":           e["ref"],
            "bin":           e["bin"],
            "value":         _to_float(e["value"]),
            "category":      e["category"],
            "source_file":   rel,
            "source_format": "mdr",
        }
        for e in obj["entries"]
    ]


def parse_txt(path: Path) -> list[dict]:
    """Parse a `.txt` session file with KEY:value header + pipe-delimited body."""
    rel = _relative(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    header: dict[str, str] = {}
    i = 0
    while i < len(lines) and lines[i].strip() != "---":
        if ":" in lines[i]:
            k, v = lines[i].split(":", 1)
            header[k.strip()] = v.strip()
        i += 1
    meta = {
        "session_id": header["SESSION"],
        "processor":  header["PROCESSOR"],
        "department": header["DEPARTMENT"],
        "timestamp":  header["TIMESTAMP"],
    }
    rows: list[dict] = []
    for line in lines[i + 1:]:
        if not line.strip():
            continue
        fields = {}
        for part in line.split("|"):
            k, v = part.split(":", 1)
            fields[k.strip()] = v.strip()
        rows.append({
            **meta,
            "ref":           fields["REF"],
            "bin":           fields["BIN"],
            "value":         _to_float(fields["READING"]),
            "category":      fields["TYPE"],
            "source_file":   rel,
            "source_format": "txt",
        })
    return rows


_DISPATCH = {".csv": parse_csv, ".mdr": parse_mdr, ".txt": parse_txt}


def load_all(root: Path) -> pd.DataFrame:
    """Walk `root`, dispatch by suffix, and return a single DataFrame with parsed timestamps.

    Timestamps are parsed via `pd.to_datetime(format="mixed")` because .csv/.mdr use ISO 8601
    with a T separator while .txt uses a space separator.
    """
    root = Path(root)
    all_rows: list[dict] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        parser = _DISPATCH.get(p.suffix)
        if parser is None:
            continue
        all_rows.extend(parser(p))

    df = pd.DataFrame(all_rows, columns=UNIFIED_COLUMNS)
    assert not df.empty, f"no data files found under {root}"
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="mixed")
    df["value"] = df["value"].astype(float)
    return df


def _relative(path: Path) -> str:
    """source_file as a short relative path like `SA/SA-0001.csv`."""
    parts = path.parts
    if "sessions" in parts:
        i = parts.index("sessions")
        return "/".join(parts[i + 1:])
    return path.name
