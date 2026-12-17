# Bluestock Mutual Fund Analytics Capstone

Project workspace for Bluestock Capstone Project I. It uses the ten CSV files supplied in the project workspace as the source of truth.

## Current status

- All 10 supplied CSVs are in `data/raw/` under their original filenames.
- `data/db/bluestock_mf.db` contains the raw source tables and normalized analytics tables.
- The Python ETL reads the exact supplied column names, retains each original CSV in a `raw_*` table, and loads the modeled tables defined in `sql/schema.sql`.
- `scripts/compute_metrics.py` computes NAV-based CAGR, volatility, Sharpe, Sortino, beta, alpha, VaR, CVaR, and maximum drawdown.
- Initial computed metrics for all 40 funds are in `data/processed/fund_sharpe_ranks.csv` and `data/processed/var_drawdown_summary.csv`.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/data_ingestion.py
python scripts/live_nav_fetch.py
python scripts/etl_pipeline.py
python scripts/compute_metrics.py
```

## Data loaded

| Source | Rows |
| --- | ---: |
| Fund master | 40 |
| NAV history | 46,000 |
| AUM by fund house | 90 |
| Monthly SIP inflows | 48 |
| Category inflows | 144 |
| Industry folio count | 21 |
| Scheme performance | 40 |
| Investor transactions | 32,778 |
| Portfolio holdings | 322 |
| Benchmark indices | 8,050 |

The NAV and benchmark series cover 2022-01-03 through 2026-05-29. See `reports/initial_data_profile.md` for a first-pass summary and data caveats.
The live mfapi.in response names do not match five of the six scheme labels paired with codes in the assignment. See `reports/live_nav_code_check.md` before using those fetched live series as scheme-specific data.

## Deliverables planned

1. Automated CSV ingestion and SQLite star schema.
2. Data quality and exploratory analysis notebooks.
3. Fund performance and risk metrics with CSV outputs.
4. Dashboard and final report/presentation.

## Data provenance

Use the supplied Bluestock capstone datasets in `data/raw/`. The pipeline records source filenames and load timestamps in `etl_run_log`. Transaction-level investor IDs and demographic attributes should stay in local analysis; share only aggregated results in reports or dashboards.
