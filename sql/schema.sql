PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    status TEXT NOT NULL,
    loaded_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_fund (
    fund_code TEXT NOT NULL,
    fund_house TEXT,
    fund_name TEXT NOT NULL,
    category TEXT,
    sub_category TEXT,
    plan TEXT,
    launch_date TEXT,
    benchmark TEXT,
    expense_ratio_pct REAL,
    exit_load_pct REAL,
    min_sip_amount REAL,
    min_lumpsum_amount REAL,
    fund_manager TEXT,
    risk_category TEXT,
    sebi_category_code TEXT,
    source_file TEXT NOT NULL,
    PRIMARY KEY (fund_code, plan)
);

CREATE TABLE IF NOT EXISTS fact_nav (
    fund_code TEXT NOT NULL,
    nav_date TEXT NOT NULL,
    nav REAL NOT NULL CHECK (nav > 0),
    source_file TEXT NOT NULL,
    UNIQUE (fund_code, nav_date)
);

CREATE TABLE IF NOT EXISTS fact_aum (
    aum_date TEXT NOT NULL,
    fund_house TEXT NOT NULL,
    aum_lakh_crore REAL,
    aum_crore REAL,
    num_schemes INTEGER,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_sip (
    month TEXT NOT NULL,
    sip_inflow_crore REAL,
    active_sip_accounts_crore REAL,
    new_sip_accounts_lakh REAL,
    sip_aum_lakh_crore REAL,
    yoy_growth_pct REAL,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_category_inflows (
    month TEXT NOT NULL,
    category TEXT NOT NULL,
    net_inflow_crore REAL,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_folio_count (
    month TEXT NOT NULL,
    total_folios_crore REAL,
    equity_folios_crore REAL,
    debt_folios_crore REAL,
    hybrid_folios_crore REAL,
    others_folios_crore REAL,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_scheme_performance (
    fund_code TEXT NOT NULL,
    fund_name TEXT,
    fund_house TEXT,
    category TEXT,
    plan TEXT,
    return_1yr_pct REAL,
    return_3yr_pct REAL,
    return_5yr_pct REAL,
    benchmark_3yr_pct REAL,
    alpha REAL,
    beta REAL,
    sharpe_ratio REAL,
    sortino_ratio REAL,
    std_dev_ann_pct REAL,
    max_drawdown_pct REAL,
    aum_crore REAL,
    expense_ratio_pct REAL,
    morningstar_rating REAL,
    risk_grade TEXT,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_transactions (
    investor_id TEXT,
    transaction_date TEXT NOT NULL,
    fund_code TEXT,
    transaction_type TEXT,
    amount_inr REAL,
    state TEXT,
    city TEXT,
    city_tier TEXT,
    age_group TEXT,
    gender TEXT,
    annual_income_lakh REAL,
    payment_mode TEXT,
    kyc_status TEXT,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_holdings (
    fund_code TEXT NOT NULL,
    stock_symbol TEXT,
    stock_name TEXT,
    sector TEXT,
    weight_pct REAL,
    market_value_cr REAL,
    current_price_inr REAL,
    portfolio_date TEXT,
    source_file TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_benchmark (
    benchmark_date TEXT NOT NULL,
    index_name TEXT NOT NULL,
    close_value REAL NOT NULL,
    source_file TEXT NOT NULL,
    UNIQUE (benchmark_date, index_name)
);

CREATE INDEX IF NOT EXISTS idx_fact_nav_fund_date ON fact_nav(fund_code, nav_date);
CREATE INDEX IF NOT EXISTS idx_fact_nav_date ON fact_nav(nav_date);
CREATE INDEX IF NOT EXISTS idx_fact_transactions_date ON fact_transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_fact_transactions_geo ON fact_transactions(state, city_tier);
CREATE INDEX IF NOT EXISTS idx_fact_benchmark_name_date ON fact_benchmark(index_name, benchmark_date);
