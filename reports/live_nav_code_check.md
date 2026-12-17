# Live NAV API Scheme-Code Check

mfapi.in returns the scheme metadata associated with each requested code. Compare this name to the requested scheme before using the NAV series in fund-specific analysis.

| Code | Requested scheme | API-reported scheme | Match | Latest NAV date |
| --- | --- | --- | --- | --- |
| 125497 | HDFC Top 100 Direct | SBI SMALL CAP FUND - Direct Plan - Growth | NO — verify code | 2026-12-16 |
| 119551 | SBI Bluechip | Aditya Birla Sun Life Banking & PSU Debt Fund - Direct Plan - IDCW-Re-investment | NO — verify code | 2026-12-16 |
| 120503 | ICICI Bluechip | Axis ELSS- Tax Saver Fund - Direct Plan - Growth Option | NO — verify code | 2026-12-16 |
| 118632 | Nippon Large Cap | Nippon India Large Cap Fund - Direct Plan - Growth Option | Yes | 2026-12-16 |
| 119092 | Axis Bluechip | HDFC Money Market Fund - Direct Plan - Growth Option | NO — verify code | 2026-12-16 |
| 120841 | Kotak Bluechip | Quant Mid Cap Fund - Direct Plan - Growth Option | NO — verify code | 2026-12-16 |

A mismatch is retained in the output CSV with both the requested and API-reported names; the NAV data is not relabeled as the requested scheme.
