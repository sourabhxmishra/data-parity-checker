# Data Parity Checker

Compare two tables — old pipeline vs new pipeline — and get a clear answer to one question: **do the numbers still match?**

![ci](https://github.com/sourabhxmishra/data-parity-checker/actions/workflows/ci.yml/badge.svg)

## Why

Every data migration has the same scary moment: you switch reports from the old pipeline to the new one, and someone asks "are these numbers the same?" Row counts alone do not answer that. This tool checks schema, keys and values, separates real differences from format-only noise (for example `2026-01-01` vs `2026-01-01T00:00:00`), and explains the likely cause of each difference.

## What it checks

- **Schema** — columns only on one side, inferred type changes
- **Counts** — rows and distinct keys on each side
- **Keys** — IDs present only on the left or only on the right
- **Column values** — differing rows per column, with samples
- **Format-only differences** — date vs datetime, `1.0` vs `1`, case/whitespace
- **Explanations** — plain-language likely causes for each class of difference

Output: console summary, a single-file HTML report, and JSON for CI. Exit code is `1` when differences exceed `--max-differences`, so it can gate a cutover in a pipeline.

## Architecture

```
old table (CSV/JSON/Parquet) ─┐
                              ├─► parity compare ─► console summary
new table (CSV/JSON/Parquet) ─┘        │          ├─► HTML report
                                       │          └─► JSON + exit code
                              schema · keys · values · explanations
```

- `src/parity/core.py` — loading (CSV/JSON via stdlib, Parquet via DuckDB) and all checks
- `src/parity/report.py` — HTML report (Jinja2)
- `src/parity/cli.py` — Typer CLI with a Rich summary table

## Quick start

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m parity compare \
  --left data/sample/appointments_old.csv \
  --right data/sample/appointments_new.csv \
  --key appointment_id \
  --html report.html --json report.json
```

The demo data is synthetic (fictional company "Sunrise Valley Senior Living", fake names). It contains known injected differences — 3 missing rows, 2 new rows, 5 changed statuses, and a date-format change on every row — and the tool finds each one. See `docs/demo-report.html`.

Useful flags: `--ignore-cols _loaded_at,updated_at` to skip audit columns, `--max-differences N` to tolerate a known number of differences in CI.

## Design decisions

- **Values compared as strings, then normalised.** Pipelines disagree on types all the time; comparing normalised strings and flagging format-only differences separately keeps real problems visible instead of drowning them in noise.
- **Explanations, not just counts.** "3 keys only on the left" is a fact; "the right side probably loaded earlier" is what an engineer actually needs at cutover time.
- **Exit code as a gate.** A parity check that cannot fail a build is a report nobody reads.

## Tests

```bash
pip install pytest
pytest -q
```

## What I'd do next

- Direct DuckDB/Postgres table inputs via connection string
- Tolerance rules per column (numeric epsilon, timestamp window)
- A `--explain` mode that checks whether missing keys are explained by a load timestamp column

## License

MIT
