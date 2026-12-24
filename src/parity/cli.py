"""CLI: parity compare --left a.csv --right b.csv --key id"""
from __future__ import annotations

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from .core import compare, load_table
from .report import render_html

app = typer.Typer(help="Compare two tables before a pipeline cutover.")


@app.callback()
def main():
    """Data parity checker."""
console = Console()


@app.command(name="compare")
def compare_cmd(
    left: str = typer.Option(..., "--left", help="Old table (CSV/JSON/Parquet)"),
    right: str = typer.Option(..., "--right", help="New table (CSV/JSON/Parquet)"),
    key: str = typer.Option(..., "--key", help="Key column present in both tables"),
    ignore_cols: str = typer.Option("", "--ignore-cols", help="Comma-separated columns to ignore"),
    html: str = typer.Option("", "--html", help="Write an HTML report to this path"),
    json_out: str = typer.Option("", "--json", help="Write a JSON report to this path"),
    max_differences: int = typer.Option(0, "--max-differences", help="Exit 1 if differences exceed this"),
):
    ignore = {c.strip() for c in ignore_cols.split(",") if c.strip()}
    report = compare(load_table(left), load_table(right), key, ignore)

    table = Table(title="Parity summary")
    table.add_column("Check"); table.add_column("Left (old)"); table.add_column("Right (new)")
    table.add_row("Rows", str(report.left_rows), str(report.right_rows))
    table.add_row("Distinct keys", str(report.left_distinct_keys), str(report.right_distinct_keys))
    table.add_row("Keys only here", str(len(report.keys_only_left)), str(len(report.keys_only_right)))
    console.print(table)
    for col, d in report.column_diffs.items():
        console.print(f"[yellow]{col}[/yellow]: {d['count']} differing row(s), {d['format_only_count']} format-only")
    for e in report.explanations:
        console.print(f"• {e}")
    console.print("[green]PASS[/green]" if report.passed else f"[red]{report.total_differences} difference(s) found[/red]")

    if html:
        with open(html, "w", encoding="utf-8") as f:
            f.write(render_html(report))
        console.print(f"HTML report: {html}")
    if json_out:
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2)
        console.print(f"JSON report: {json_out}")
    sys.exit(0 if report.total_differences <= max_differences else 1)


if __name__ == "__main__":
    app()
