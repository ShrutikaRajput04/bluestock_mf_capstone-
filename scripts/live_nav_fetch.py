"""Fetch current scheme NAV histories from the public mfapi.in endpoint."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "raw" / "live_nav"
BASE_URL = "https://api.mfapi.in/mf/{scheme_code}"
SCHEMES = {
    "125497": "HDFC Top 100 Direct",
    "119551": "SBI Bluechip",
    "120503": "ICICI Bluechip",
    "118632": "Nippon Large Cap",
    "119092": "Axis Bluechip",
    "120841": "Kotak Bluechip",
}


def fetch_scheme(session: requests.Session, scheme_code: str, expected_name: str) -> pd.DataFrame:
    response = session.get(BASE_URL.format(scheme_code=scheme_code), timeout=30)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "SUCCESS" or not payload.get("data"):
        raise ValueError(f"mfapi.in returned no NAV history for scheme {scheme_code}: {payload.get('status')}")

    meta = payload.get("meta") or {}
    frame = pd.DataFrame(payload["data"])
    if not {"date", "nav"}.issubset(frame.columns):
        raise ValueError(f"Unexpected NAV response fields for scheme {scheme_code}: {list(frame.columns)}")
    frame["scheme_code"] = str(scheme_code)
    frame["requested_scheme_name"] = expected_name
    frame["scheme_name"] = meta.get("scheme_name", expected_name)
    expected_brand = expected_name.split()[0].casefold()
    frame["scheme_match"] = frame["scheme_name"].astype(str).str.casefold().str.contains(expected_brand, regex=False)
    frame["fund_house"] = meta.get("fund_house")
    frame["fetched_at_utc"] = datetime.now(timezone.utc).isoformat()
    frame["nav"] = pd.to_numeric(frame["nav"], errors="coerce")
    frame["date"] = pd.to_datetime(frame["date"], format="%d-%m-%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    frame = frame.dropna(subset=["date", "nav"]).loc[:, [
        "scheme_code", "requested_scheme_name", "scheme_name", "scheme_match", "fund_house", "date", "nav", "fetched_at_utc"
    ]]
    return frame.sort_values("date", ascending=False).reset_index(drop=True)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    mapping_checks = []
    with requests.Session() as session:
        session.headers.update({"User-Agent": "Bluestock-MF-Capstone/1.0"})
        for code, name in SCHEMES.items():
            frame = fetch_scheme(session, code, name)
            path = OUTPUT_DIR / f"mfapi_{code}.csv"
            frame.to_csv(path, index=False)
            latest = frame.iloc[0]
            mapping_checks.append({
                "scheme_code": code,
                "requested_scheme_name": name,
                "api_scheme_name": latest["scheme_name"],
                "scheme_match": bool(latest["scheme_match"]),
                "latest_nav_date": latest["date"],
                "latest_nav": latest["nav"],
                "history_rows": len(frame),
            })
            status = "OK" if latest["scheme_match"] else "CODE/NAME MISMATCH"
            print(f"{status} | {code} | expected {name} | API reports {latest['scheme_name']} | latest NAV {latest['nav']} on {latest['date']} | {len(frame)} rows")
    report_path = ROOT / "reports" / "live_nav_code_check.csv"
    checks = pd.DataFrame(mapping_checks)
    checks.to_csv(report_path, index=False)
    markdown = [
        "# Live NAV API Scheme-Code Check",
        "",
        "mfapi.in returns the scheme metadata associated with each requested code. Compare this name to the requested scheme before using the NAV series in fund-specific analysis.",
        "",
        "| Code | Requested scheme | API-reported scheme | Match | Latest NAV date |",
        "| --- | --- | --- | --- | --- |",
    ]
    for check in mapping_checks:
        markdown.append(
            f"| {check['scheme_code']} | {check['requested_scheme_name']} | {check['api_scheme_name']} | "
            f"{'Yes' if check['scheme_match'] else 'NO — verify code'} | {check['latest_nav_date']} |"
        )
    markdown.extend(["", "A mismatch is retained in the output CSV with both the requested and API-reported names; the NAV data is not relabeled as the requested scheme."])
    (ROOT / "reports" / "live_nav_code_check.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    print(f"Wrote scheme-code check: {report_path}")


if __name__ == "__main__":
    main()
