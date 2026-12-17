# Initial Data Profile

This profile describes the supplied capstone CSVs loaded into SQLite. It is a first-pass inventory, not a substitute for the notebook analysis or data validation.

## Coverage

- 40 fund records and 40 scheme-performance records.
- 46,000 NAV observations across 40 AMFI codes, from 2022-01-03 to 2026-05-29.
- 8,050 benchmark observations: seven indices with 1,150 dates each, over the same period.
- 90 fund-house AUM observations, 48 monthly SIP records, 144 category-inflow records, and 21 industry folio-count records.
- 32,778 investor transactions and 322 portfolio holding rows.

## Early observations from the supplied data

- Monthly SIP inflows range from ₹11,517 crore in January 2022 to ₹31,002 crore in December 2025. These are the first and last months in the provided SIP file.
- The largest reported December 2025 AUM is SBI Mutual Fund at ₹12.5 lakh crore; this matches the project brief's stated anchor.
- In the supplied scheme-performance file, the top five `return_3yr_pct` values are all Small Cap schemes. The highest listed value is SBI Small Cap Fund - Regular Plan - Growth at 23.39%.
- Investor transactions are a provided sample: 19,716 SIP, 8,095 Lumpsum, and 4,967 Redemption rows. Do not treat these counts or amounts as industry-wide totals.
- The transaction sample has 5,000 distinct investor IDs. Keep investor-level rows private and use aggregated age, city-tier, state, and payment-mode summaries in presentation material.

## Data interpretation notes

- The fund master uses broad labels such as `Equity`; scheme-performance rows use more specific categories such as `Large Cap` and `Small Cap`. Preserve both source fields and document which table drives each analysis.
- NAV-based risk metrics will be recomputed from the daily NAV series. The supplied scheme-performance file also contains precomputed metrics; use it for comparison and validation rather than silently treating it as the calculation source.
- Benchmark identifiers are `NIFTY50`, `NIFTY100`, `NIFTY500`, `NIFTY_MIDCAP150`, `BSE_SMALLCAP`, `CRISIL_GILT`, and `CRISIL_LIQUID`. Normalize fund benchmark labels such as `NIFTY 100 TRI` before joining.
