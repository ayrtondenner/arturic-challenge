from pathlib import Path

import pandas as pd
import pytest

from mdr_parsers import load_all, parse_csv, parse_mdr, parse_txt

QO = Path(__file__).resolve().parents[1] / "macro_data_refinement" / "quarterly_output" / "sessions"

UNIFIED_KEYS = {
    "session_id", "processor", "department", "timestamp",
    "ref", "bin", "value", "category", "source_file", "source_format",
}


def test_parse_csv_sa_0001():
    rows = parse_csv(QO / "SA" / "SA-0001.csv")
    assert len(rows) >= 3
    assert set(rows[0].keys()) >= UNIFIED_KEYS
    r0 = rows[0]
    assert r0["session_id"] == "SA-0001"
    assert r0["processor"] == "Felix.G"
    assert r0["department"] == "SA"
    assert r0["timestamp"] == "2025-12-24T13:50:00"
    assert r0["ref"] == "BL-D384"
    assert r0["bin"] == "BL"
    assert r0["value"] == pytest.approx(398.5)
    assert r0["category"] == "beta"
    assert r0["source_format"] == "csv"


def test_parse_mdr_mdr_0001():
    rows = parse_mdr(QO / "MDR" / "MDR-0001.mdr")
    assert len(rows) == 8
    r0 = rows[0]
    assert r0["session_id"] == "MDR-0001"
    assert r0["processor"] == "Nora.K"
    assert r0["department"] == "MDR"
    assert r0["timestamp"] == "2025-11-05T11:14:00"
    assert r0["ref"] == "AX-A002"
    assert r0["bin"] == "AX"
    assert r0["value"] == pytest.approx(372.93)
    assert r0["category"] == "alpha"
    assert r0["source_format"] == "mdr"


def test_parse_txt_wb_0001():
    rows = parse_txt(QO / "WB" / "WB-0001.txt")
    assert len(rows) >= 1
    r0 = rows[0]
    assert r0["session_id"] == "WB-0001"
    assert r0["processor"] == "Dr.Voss"
    assert r0["department"] == "WB"
    assert r0["timestamp"] == "2025-12-25 12:34:00"
    assert r0["ref"] == "AX-E635"
    assert r0["bin"] == "AX"
    assert r0["value"] == pytest.approx(400.34)
    assert r0["category"] == "gamma"
    assert r0["source_format"] == "txt"


def test_parsers_preserve_all_unified_keys():
    for path in [
        next(QO.rglob("*.csv")),
        next(QO.rglob("*.mdr")),
        next(QO.rglob("*.txt")),
    ]:
        parser = {"csv": parse_csv, "mdr": parse_mdr, "txt": parse_txt}[path.suffix[1:]]
        rows = parser(path)
        assert rows, f"parser for {path.suffix} returned no rows"
        for row in rows:
            assert UNIFIED_KEYS <= set(row.keys())


def test_load_all_shape_and_types():
    df = load_all(QO)
    assert len(df) > 1000, "expected thousands of entry rows"
    assert set(df.columns) >= UNIFIED_KEYS
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])
    assert pd.api.types.is_float_dtype(df["value"])
    assert set(df["source_format"].unique()) == {"csv", "mdr", "txt"}


def test_load_all_source_file_has_known_suffixes():
    df = load_all(QO)
    assert df["source_file"].str.endswith((".csv", ".mdr", ".txt")).all()
