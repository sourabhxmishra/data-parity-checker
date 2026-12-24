"""Core parity checks: schema, counts, keys, column diffs, explanations."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path


def load_table(path: str) -> list[dict]:
    """Load a CSV, JSON, or Parquet file into a list of row dicts (all values as strings)."""
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".csv":
        with p.open(newline="", encoding="utf-8") as f:
            return [{k: (v if v is not None else "") for k, v in row.items()} for row in csv.DictReader(f)]
    if suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return [{k: "" if v is None else str(v) for k, v in row.items()} for row in data]
    if suffix in (".parquet", ".pq"):
        import duckdb

        con = duckdb.connect()
        rel = con.execute("SELECT * FROM read_parquet(?)", [str(p)])
        cols = [d[0] for d in rel.description]
        return [{c: "" if v is None else str(v) for c, v in zip(cols, row)} for row in rel.fetchall()]
    raise ValueError(f"Unsupported file type: {suffix} (use .csv, .json or .parquet)")


def _columns(rows: list[dict]) -> list[str]:
    cols: list[str] = []
    for row in rows:
        for c in row:
            if c not in cols:
                cols.append(c)
    return cols


def _infer_type(values: list[str]) -> str:
    vals = [v for v in values if v != ""]
    if not vals:
        return "empty"
    def is_int(v):
        try:
            int(v); return True
        except ValueError:
            return False
    def is_float(v):
        try:
            float(v); return True
        except ValueError:
            return False
    if all(is_int(v) for v in vals):
        return "integer"
    if all(is_float(v) for v in vals):
        return "number"
    return "text"


@dataclass
class ParityReport:
    key: str
    left_rows: int
    right_rows: int
    left_distinct_keys: int
    right_distinct_keys: int
    columns_only_left: list = field(default_factory=list)
    columns_only_right: list = field(default_factory=list)
    type_changes: list = field(default_factory=list)
    keys_only_left: list = field(default_factory=list)
    keys_only_right: list = field(default_factory=list)
    column_diffs: dict = field(default_factory=dict)
    explanations: list = field(default_factory=list)

    @property
    def total_differences(self) -> int:
        return (
            len(self.columns_only_left) + len(self.columns_only_right)
            + len(self.type_changes) + len(self.keys_only_left)
            + len(self.keys_only_right)
            + sum(d["count"] for d in self.column_diffs.values())
        )

    @property
    def passed(self) -> bool:
        return self.total_differences == 0

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "passed": self.passed,
            "total_differences": self.total_differences,
            "left_rows": self.left_rows,
            "right_rows": self.right_rows,
            "left_distinct_keys": self.left_distinct_keys,
            "right_distinct_keys": self.right_distinct_keys,
            "columns_only_left": self.columns_only_left,
            "columns_only_right": self.columns_only_right,
            "type_changes": self.type_changes,
            "keys_only_left": self.keys_only_left,
            "keys_only_right": self.keys_only_right,
            "column_diffs": self.column_diffs,
            "explanations": self.explanations,
        }


def _is_format_only(a: str, b: str) -> bool:
    """True when two values differ only in formatting (date vs datetime, 1.0 vs 1, case/space)."""
    if a.strip().lower() == b.strip().lower():
        return True
    # date vs datetime
    if a[:10] == b[:10] and ("T" in a or "T" in b or " " in a or " " in b):
        return True
    try:
        return float(a) == float(b)
    except ValueError:
        return False


def compare(left: list[dict], right: list[dict], key: str,
            ignore_cols: set | None = None, sample_size: int = 5) -> ParityReport:
    ignore = set(ignore_cols or set())
    lcols = [c for c in _columns(left) if c not in ignore]
    rcols = [c for c in _columns(right) if c not in ignore]
    report = ParityReport(
        key=key,
        left_rows=len(left), right_rows=len(right),
        left_distinct_keys=len({r.get(key, "") for r in left}),
        right_distinct_keys=len({r.get(key, "") for r in right}),
        columns_only_left=[c for c in lcols if c not in rcols],
        columns_only_right=[c for c in rcols if c not in lcols],
    )
    common = [c for c in lcols if c in rcols]
    for c in common:
        lt = _infer_type([r.get(c, "") for r in left])
        rt = _infer_type([r.get(c, "") for r in right])
        if lt != rt and "empty" not in (lt, rt):
            report.type_changes.append({"column": c, "left_type": lt, "right_type": rt})

    lmap = {r.get(key, ""): r for r in left}
    rmap = {r.get(key, ""): r for r in right}
    report.keys_only_left = sorted(set(lmap) - set(rmap))
    report.keys_only_right = sorted(set(rmap) - set(lmap))

    for c in common:
        if c == key:
            continue
        diffs = []
        format_only = 0
        for k in sorted(set(lmap) & set(rmap)):
            lv, rv = lmap[k].get(c, ""), rmap[k].get(c, "")
            if lv != rv:
                if _is_format_only(lv, rv):
                    format_only += 1
                diffs.append({"key": k, "left": lv, "right": rv})
        if diffs:
            report.column_diffs[c] = {
                "count": len(diffs),
                "format_only_count": format_only,
                "samples": diffs[:sample_size],
            }
            if format_only == len(diffs):
                report.explanations.append(
                    f"Column '{c}': all {len(diffs)} differences are format-only "
                    f"(e.g. date vs datetime, or 1.0 vs 1) — values agree after normalising."
                )
    if report.keys_only_left:
        report.explanations.append(
            f"{len(report.keys_only_left)} key(s) exist only on the left. "
            "Common causes: the right side loaded earlier, a filter dropped them, or they were deleted at source."
        )
    if report.keys_only_right:
        report.explanations.append(
            f"{len(report.keys_only_right)} key(s) exist only on the right. "
            "Common causes: new rows arrived after the left snapshot, or the left load missed a partition."
        )
    if report.passed:
        report.explanations.append("No differences found. The two tables match on schema, keys and values.")
    return report
