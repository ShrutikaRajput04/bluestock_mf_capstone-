"""Load the supplied Bluestock CSVs into SQLite raw and analytics tables."""

from __future__ import annotations

import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "db" / "bluestock_mf.db"
LOG_PATH = ROOT / "logs" / "etl.log"

# Canonical SQLite table and source column mappings, based on the provided CSV headers.
SOURCES = {
    "01_fund_master.csv": ("fund_master", "dim_fund", {
        "fund_code": "amfi_code", "fund_house": "fund_house", "fund_name": "scheme_name",
        "category": "category", "sub_category": "sub_category", "plan": "plan",
        "launch_date": "launch_date", "benchmark": "benchmark", "expense_ratio_pct": "expense_ratio_pct",
        "exit_load_pct": "exit_load_pct", "min_sip_amount": "min_sip_amount",
        "min_lumpsum_amount": "min_lumpsum_amount", "fund_manager": "fund_manager",
        "risk_category": "risk_category", "sebi_category_code": "sebi_category_code",
    }),
    "02_nav_history.csv": ("nav_history", "fact_nav", {
        "fund_code": "amfi_code", "nav_date": "date", "nav": "nav",
    }),
    "03_aum_by_fund_house.csv": ("aum_by_fund_house", "fact_aum", {
        "aum_date": "date", "fund_house": "fund_house", "aum_lakh_crore": "aum_lakh_crore",
        "aum_crore": "aum_crore", "num_schemes": "num_schemes",
    }),
    "04_monthly_sip_inflows.csv": ("monthly_sip_inflows", "fact_sip", {
        "month": "month", "sip_inflow_crore": "sip_inflow_crore",
        "active_sip_accounts_crore": "active_sip_accounts_crore",
        "new_sip_accounts_lakh": "new_sip_accounts_lakh", "sip_aum_lakh_crore": "sip_aum_lakh_crore",
        "yoy_growth_pct": "yoy_growth_pct",
    }),
    "05_category_inflows.csv": ("category_inflows", "fact_category_inflows", {
        "month": "month", "category": "category", "net_inflow_crore": "net_inflow_crore",
    }),
    "06_industry_folio_count.csv": ("industry_folio_count", "fact_folio_count", {
        "month": "month", "total_folios_crore": "total_folios_crore",
        "equity_folios_crore": "equity_folios_crore", "debt_folios_crore": "debt_folios_crore",
        "hybrid_folios_crore": "hybrid_folios_crore", "others_folios_crore": "others_folios_crore",
    }),
    "07_scheme_performance.csv": ("scheme_performance", "fact_scheme_performance", {
        "fund_code": "amfi_code", "fund_name": "scheme_name", "fund_house": "fund_house",
        "category": "category", "plan": "plan", "return_1yr_pct": "return_1yr_pct",
        "return_3yr_pct": "return_3yr_pct", "return_5yr_pct": "return_5yr_pct",
        "benchmark_3yr_pct": "benchmark_3yr_pct", "alpha": "alpha", "beta": "beta",
        "sharpe_ratio": "sharpe_ratio", "sortino_ratio": "sortino_ratio",
        "std_dev_ann_pct": "std_dev_ann_pct", "max_drawdown_pct": "max_drawdown_pct",
        "aum_crore": "aum_crore", "expense_ratio_pct": "expense_ratio_pct",
        "morningstar_rating": "morningstar_rating", "risk_grade": "risk_grade",
    }),
    "08_investor_transactions.csv": ("investor_transactions", "fact_transactions", {
        "investor_id": "investor_id", "transaction_date": "transaction_date",
        "fund_code": "amfi_code", "transaction_type": "transaction_type", "amount_inr": "amount_inr",
        "state": "state", "city": "city", "city_tier": "city_tier", "age_group": "age_group",
        "gender": "gender", "annual_income_lakh": "annual_income_lakh",
        "payment_mode": "payment_mode", "kyc_status": "kyc_status",
    }),
    "09_portfolio_holdings.csv": ("portfolio_holdings", "fact_holdings", {
        "fund_code": "amfi_code", "stock_symbol": "stock_symbol", "stock_name": "stock_name",
        "sector": "sector", "weight_pct": "weight_pct", "market_value_cr": "market_value_cr",
        "current_price_inr": "current_price_inr", "portfolio_date": "portfolio_date",
    }),
    "10_benchmark_indices.csv": ("benchmark_indices", "fact_benchmark", {
        "benchmark_date": "date", "index_name": "index_name", "close_value": "close_value",
    }),
}

NUMERIC_COLUMNS = {
    "expense_ratio_pct", "exit_load_pct", "min_sip_amount", "min_lumpsum_amount", "nav",
    "aum_lakh_crore", "aum_crore", "num_schemes", "sip_inflow_crore",
    "active_sip_accounts_crore", "new_sip_accounts_lakh", "sip_aum_lakh_crore",
    "yoy_growth_pct", "net_inflow_crore", "total_folios_crore", "equity_folios_crore",
    "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore", "return_1yr_pct",
    "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta",
    "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct",
    "morningstar_rating", "amount_inr", "annual_income_lakh", "weight_pct",
    "market_value_cr", "current_price_inr", "close_value",
}


def configure_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
    )


def clean_column_name(value: object) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", str(value).strip().lower()).strip("_")


def read_source(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, dtype="string", encoding="utf-8-sig")
    frame.columns = [clean_column_name(column) for column in frame.columns]
    return frame


def normalize(source: pd.DataFrame, mapping: dict[str, str], filename: str) -> pd.DataFrame:
    missing = [column for column in mapping.values() if column not in source.columns]
    if missing:
        raise ValueError(f"{filename}: expected columns not found: {', '.join(missing)}")
    frame = source.rename(columns={value: key for key, value in mapping.items()})[list(mapping)].copy()
    for column in frame.columns:
        if column in NUMERIC_COLUMNS:
            frame[column] = pd.to_numeric(frame[column].str.replace(",", "", regex=False), errors="coerce")
        elif column in {"fund_code"}:
            frame[column] = frame[column].str.strip()
    frame["source_file"] = filename
    return frame


def deduplicate_modeled_rows(table: str, frame: pd.DataFrame) -> pd.DataFrame:
    keys = {
        "dim_fund": ["fund_code", "plan"],
        "fact_nav": ["fund_code", "nav_date"],
        "fact_benchmark": ["benchmark_date", "index_name"],
    }.get(table)
    return frame.drop_duplicates(keys, keep="last") if keys else frame


def load_all(connection: sqlite3.Connection) -> None:
    # Rebuild modeled tables as one coherent snapshot; retain history in etl_run_log.
    for _, table, _ in SOURCES.values():
        connection.execute(f'DELETE FROM "{table}"')
    connection.execute("DELETE FROM dim_fund")

    for filename, (raw_table, modeled_table, mapping) in SOURCES.items():
        path = RAW_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Required source file is missing: {path}")
        source = read_source(path)
        source.to_sql(f"raw_{raw_table}", connection, if_exists="replace", index=False)
        modeled = deduplicate_modeled_rows(modeled_table, normalize(source, mapping, filename))
        modeled.to_sql(modeled_table, connection, if_exists="append", index=False)
        connection.execute(
            "INSERT INTO etl_run_log(source_file, row_count, status, loaded_at_utc) VALUES (?, ?, ?, ?)",
            (filename, len(source), "loaded", datetime.now(timezone.utc).isoformat()),
        )
        logging.info("Loaded %s: %s rows into raw_%s and %s", filename, len(source), raw_table, modeled_table)


def main() -> None:
    configure_logging()
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw data folder does not exist: {RAW_DIR}")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    with sqlite3.connect(DB_PATH) as connection:
        connection.executescript(schema)
        load_all(connection)
        connection.commit()
    logging.info("ETL complete: %s", DB_PATH)


if __name__ == "__main__":
    main()
