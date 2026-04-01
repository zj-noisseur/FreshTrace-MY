import argparse
from datetime import datetime, timedelta
from typing import Any, Dict

from dotenv import load_dotenv
from fastapi.testclient import TestClient

import api


def head(text: str, n: int = 700) -> str:
    return text if len(text) <= n else text[:n] + "..."


def print_section(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def validate_reality_window(payload: Dict[str, Any], target_date: str) -> None:
    print_section("Reality Window Validation")
    reality = (payload.get("agentic_reality_news") or {}).get("articles") or []
    if not reality:
        print("No reality articles returned.")
        return

    t = datetime.strptime(target_date, "%Y-%m-%d")
    end = t + timedelta(weeks=8)
    violations = []
    for art in reality:
        d = (art.get("date") or "")[:10]
        try:
            dt = datetime.strptime(d, "%Y-%m-%d")
        except Exception:
            violations.append((d, art.get("title", "")))
            continue
        if not (t <= dt <= end):
            violations.append((d, art.get("title", "")))

    print(f"Target date: {target_date}")
    print(f"Allowed window: {target_date} .. {end.strftime('%Y-%m-%d')}")
    print(f"Reality articles checked: {len(reality)}")
    if violations:
        print(f"Window violations: {len(violations)}")
        for d, title in violations[:5]:
            print(f" - {d} | {head(title, 120)}")
    else:
        print("Window violations: 0")


def main() -> None:
    parser = argparse.ArgumentParser(description="Local FastAPI endpoint smoke tests")
    parser.add_argument(
        "--target-date",
        default="",
        help="Optional target date YYYY-MM-DD for /simulate_contract. Defaults to latest available date.",
    )
    args = parser.parse_args()

    load_dotenv(override=True)
    client = TestClient(api.app)

    print_section("[1/5] GET /")
    r = client.get("/")
    print("Status:", r.status_code)
    print("Body:", head(r.text))

    print_section("[2/5] GET /health")
    r = client.get("/health")
    print("Status:", r.status_code)
    print("Body:", head(r.text))

    print_section("[3/5] GET /available_dates")
    r = client.get("/available_dates")
    print("Status:", r.status_code)
    print("Body head:", head(r.text, 900))
    dates = r.json().get("dates", []) if r.status_code == 200 else []
    if not dates:
        raise RuntimeError("No dates available from /available_dates")
    target_date = args.target_date or dates[-1]
    print("Selected target_date:", target_date)

    print_section("[4/5] GET /forecast")
    r = client.get("/forecast")
    print("Status:", r.status_code)
    print("Body head:", head(r.text, 1200))

    print_section("[5/5] GET /simulate_contract")
    r = client.get("/simulate_contract", params={"target_date": target_date})
    print("Status:", r.status_code)
    print("Body head:", head(r.text, 1500))
    if r.status_code == 200:
        validate_reality_window(r.json(), target_date)


if __name__ == "__main__":
    main()
