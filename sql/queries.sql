-- NAV history for one scheme
SELECT f.fund_name, n.nav_date, n.nav
FROM fact_nav AS n
JOIN dim_fund AS f USING (fund_code)
WHERE f.fund_code = :fund_code
ORDER BY n.nav_date;

-- Latest available NAV for every scheme
WITH ranked AS (
    SELECT fund_code, nav_date, nav,
           ROW_NUMBER() OVER (PARTITION BY fund_code ORDER BY nav_date DESC) AS rn
    FROM fact_nav
)
SELECT f.fund_name, f.amc_name, f.category, r.nav_date, r.nav
FROM ranked AS r
JOIN dim_fund AS f USING (fund_code)
WHERE r.rn = 1
ORDER BY f.amc_name, f.fund_name;
