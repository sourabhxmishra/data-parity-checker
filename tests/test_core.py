import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from parity.core import compare, load_table
from parity.report import render_html

LEFT = [
    {"id": "1", "name": "Asha", "status": "active", "visit_date": "2026-01-01"},
    {"id": "2", "name": "Ravi", "status": "active", "visit_date": "2026-01-02"},
    {"id": "3", "name": "Meena", "status": "closed", "visit_date": "2026-01-03"},
]
RIGHT = [
    {"id": "1", "name": "Asha", "status": "active", "visit_date": "2026-01-01T00:00:00"},
    {"id": "2", "name": "Ravi", "status": "closed", "visit_date": "2026-01-02"},
    {"id": "4", "name": "Kiran", "status": "active", "visit_date": "2026-01-04"},
]


def test_identical_tables_pass():
    r = compare(LEFT, [dict(x) for x in LEFT], "id")
    assert r.passed and r.total_differences == 0


def test_keys_only_on_each_side():
    r = compare(LEFT, RIGHT, "id")
    assert r.keys_only_left == ["3"]
    assert r.keys_only_right == ["4"]


def test_column_diff_and_format_only():
    r = compare(LEFT, RIGHT, "id")
    assert r.column_diffs["status"]["count"] == 1
    assert r.column_diffs["visit_date"]["format_only_count"] == 1


def test_schema_diff():
    right = [dict(x, extra="x") for x in LEFT]
    r = compare(LEFT, right, "id")
    assert r.columns_only_right == ["extra"]


def test_ignore_cols():
    left = [dict(x, _loaded_at="2026-01-01") for x in LEFT]
    right = [dict(x, _loaded_at="2026-01-02") for x in LEFT]
    assert compare(left, right, "id", {"_loaded_at"}).passed


def test_html_report_renders():
    html = render_html(compare(LEFT, RIGHT, "id"))
    assert "DIFFERENCES FOUND" in html and "status" in html


def test_load_csv(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("id,name\n1,Asha\n", encoding="utf-8")
    assert load_table(str(p)) == [{"id": "1", "name": "Asha"}]
