"""Compute NAV-based performance and downside-risk metrics for each fund."""

from __future__ import annotations

import logging
import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "db" / "bluestock_mf.db"
OUT_DIR = ROOT / "data" / "processed"
TRADING_DAYS = 252


def normalize_index_name(value: str) -> str:
    normalized = re.sub(r"[^A-Z0-9]", "", value.upper()).replace("TRI", "")
    if normalized.startswith("CRISIL") and "GILT" in normalized:
        return "CRISILGILT"
    if normalized.startswith("CRISIL") and "LIQUID" in normalized:
        return "CRISILLIQUID"
    return normalized


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    with sqlite3.connect(DB_PATH) as connection:
        nav = pd.read_sql_query(
            "SELECT fund_code, nav_date, nav FROM fact_nav ORDER BY fund_code, nav_date", connection
        )
        funds = pd.read_sql_query(
            "SELECT fund_code, fund_name, fund_house, category, benchmark FROM dim_fund", connection
        )
        benchmark = pd.read_sql_query(
            "SELECT benchmark_date, index_name, close_value FROM fact_benchmark ORDER BY index_name, benchmark_date",
            connection,
        )
    if nav.empty or funds.empty:
        raise ValueError("No fund NAV data found. Run scripts/etl_pipeline.py first.")
    nav["nav_date"] = pd.to_datetime(nav["nav_date"], errors="coerce")
    benchmark["benchmark_date"] = pd.to_datetime(benchmark["benchmark_date"], errors="coerce")
    return nav.dropna(subset=["nav_date", "nav"]), funds, benchmark.dropna(subset=["benchmark_date", "close_value"])


def benchmark_returns(benchmark: pd.DataFrame, benchmark_name: str | None) -> pd.Series | None:
    if not benchmark_name or benchmark.empty:
        return None
    requested = normalize_index_name(benchmark_name)
    matches = benchmark.loc[
        benchmark["index_name"].map(normalize_index_name).eq(requested)
    ].sort_values("benchmark_date")
    if matches.empty:
        return None
    series = matches.set_index("benchmark_date")["close_value"].astype(float)
    return series.pct_change(fill_method=None).dropna()


def calculate_fund_metrics(group: pd.DataFrame, fund: pd.Series, all_benchmark: pd.DataFrame) -> dict[str, object]:
    prices = group.sort_values("nav_date").drop_duplicates("nav_date").set_index("nav_date")["nav"].astype(float)
    returns = prices.pct_change(fill_method=None).dropna()
    if len(returns) < 2 or (prices <= 0).any():
        return {}

    daily_mean = returns.mean()
    daily_vol = returns.std(ddof=1)
    downside = np.minimum(returns.to_numpy(), 0.0)
    downside_vol = float(np.sqrt(np.mean(downside ** 2))) if len(downside) else np.nan
    sharpe = np.sqrt(TRADING_DAYS) * daily_mean / daily_vol if daily_vol > 0 else np.nan
    sortino = np.sqrt(TRADING_DAYS) * daily_mean / downside_vol if downside_vol > 0 else np.nan
    cagr = (prices.iloc[-1] / prices.iloc[0]) ** (TRADING_DAYS / len(returns)) - 1
    running_peak = prices.cummax()
    drawdown = prices / running_peak - 1
    var_threshold = returns.quantile(0.05)
    cvar = returns.loc[returns <= var_threshold].mean()

    beta = alpha = np.nan
    benchmark = benchmark_returns(all_benchmark, fund.get("benchmark"))
    if benchmark is not None:
        aligned = pd.concat([returns.rename("fund"), benchmark.rename("benchmark")], axis=1).dropna()
        if len(aligned) >= 30 and aligned["benchmark"].var(ddof=1) > 0:
            beta = aligned["fund"].cov(aligned["benchmark"]) / aligned["benchmark"].var(ddof=1)
            alpha = TRADING_DAYS * (aligned["fund"].mean() - beta * aligned["benchmark"].mean())

    return {
        "fund_code": str(fund["fund_code"]),
        "fund_name": fund["fund_name"],
        "fund_house": fund["fund_house"],
        "category": fund["category"],
        "benchmark": fund.get("benchmark"),
        "observations": int(len(returns)),
        "cagr_pct": 100 * cagr,
        "volatility_ann_pct": 100 * daily_vol * np.sqrt(TRADING_DAYS),
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "beta": beta,
        "alpha_ann_pct": 100 * alpha if pd.notna(alpha) else np.nan,
        "var_95_daily_pct": -100 * var_threshold,
        "cvar_95_daily_pct": -100 * cvar,
        "max_drawdown_pct": 100 * drawdown.min(),
        "period_start": prices.index.min().date().isoformat(),
        "period_end": prices.index.max().date().isoformat(),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    nav, funds, benchmark = load_inputs()
    fund_lookup = funds.set_index("fund_code", drop=False)
    metrics = []
    for fund_code, group in nav.groupby("fund_code", sort=False):
        if fund_code not in fund_lookup.index:
            continue
        result = calculate_fund_metrics(group, fund_lookup.loc[fund_code], benchmark)
        if result:
            metrics.append(result)
    if not metrics:
        raise ValueError("No fund had enough clean NAV history to calculate metrics.")

    result = pd.DataFrame(metrics)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rank_cols = ["fund_code", "fund_name", "fund_house", "category", "benchmark", "observations",
                 "cagr_pct", "volatility_ann_pct", "sharpe_ratio", "sortino_ratio", "beta", "alpha_ann_pct"]
    risk_cols = ["fund_code", "fund_name", "category", "var_95_daily_pct", "cvar_95_daily_pct",
                 "max_drawdown_pct", "period_start", "period_end"]
    result.sort_values("sharpe_ratio", ascending=False)[rank_cols].to_csv(OUT_DIR / "fund_sharpe_ranks.csv", index=False)
    result[risk_cols].to_csv(OUT_DIR / "var_drawdown_summary.csv", index=False)
    logging.info("Wrote metrics for %s funds to %s", len(result), OUT_DIR)


if __name__ == "__main__":
    main()
