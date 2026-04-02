import argparse
import json
import os
from pathlib import Path
from uuid import uuid4

import psycopg2


def load_farms() -> list[dict]:
    farms_path = Path(__file__).resolve().parents[1] / "src" / "data" / "farms.json"
    with farms_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def find_farm(farms: list[dict], name: str) -> dict | None:
    for farm in farms:
        if farm.get("Farm Name") == name:
            return farm
    return None


def seed_personas(conn) -> None:
    farms = load_farms()
    persona_seeds = [
        {"name": "Leelim Poultry Enterprise", "role": "farmer"},
        {"name": "Ng Kean Lee", "role": "farmer"},
        {"name": "DLH Farm Sdn. Bhd", "role": "farmer"},
        {"name": "T&H Hightech Close House", "role": "farmer"},
        {"name": "Taiping Farm", "role": "middleman"},
        {"name": "Segari Poultry & Farm", "role": "middleman"},
    ]

    with conn:
        with conn.cursor() as cur:
            for persona in persona_seeds:
                farm = find_farm(farms, persona["name"])
                district = farm.get("District") if farm else None
                cur.execute(
                    """
                    insert into personas (id, name, role, district)
                    values (%s, %s, %s, %s)
                    on conflict (name)
                    do update set role = excluded.role, district = excluded.district
                    """,
                    (uuid4(), persona["name"], persona["role"], district),
                )


def reset_tables(conn) -> None:
    with conn:
        with conn.cursor() as cur:
            cur.execute("truncate table contract_bids cascade")
            cur.execute("truncate table contract_pledges cascade")
            cur.execute("truncate table contract_blocks cascade")
            cur.execute("truncate table personas cascade")


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset contract-related tables.")
    parser.add_argument("--seed-personas", action="store_true", help="Recreate example personas from farms.json")
    args = parser.parse_args()

    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL is not set.")
    conn = psycopg2.connect(db_url)

    try:
        reset_tables(conn)
        if args.seed_personas:
            seed_personas(conn)
        print("Contract tables reset complete.")
        if args.seed_personas:
            print("Example personas seeded.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
