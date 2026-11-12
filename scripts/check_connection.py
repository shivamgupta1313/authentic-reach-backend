"""Verify the environment and Supabase connection.

Usage (from the project root, venv active):
    python scripts/check_connection.py

Prints PASS / FAIL for each step and never prints secret values.
Exit code is 0 only if every step passes.
"""
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Config  # noqa: E402

failures = 0


def step(name: str, fn):
    global failures
    try:
        detail = fn()
        print(f"PASS  {name}" + (f" - {detail}" if detail else ""))
        return True
    except Exception as exc:  # noqa: BLE001
        failures += 1
        print(f"FAIL  {name} - {type(exc).__name__}: {exc}")
        return False


def mask(value: str) -> str:
    return (value[:14] + "...") if value else "(empty)"


def check_config():
    Config.validate()
    return "mode=" + ("sqlite" if Config.USE_SQLITE else "supabase")


def check_key_formats():
    problems = []
    if not Config.SUPABASE_ANON_KEY.startswith(("sb_publishable_", "eyJ")):
        problems.append("SUPABASE_ANON_KEY is not a publishable/anon key")
    if Config.SUPABASE_SERVICE_ROLE_KEY.startswith("sb_publishable_"):
        problems.append("SUPABASE_SERVICE_ROLE_KEY holds the PUBLISHABLE key")
    if Config.SUPABASE_ANON_KEY.startswith("sb_secret_"):
        problems.append("SUPABASE_ANON_KEY holds the SECRET key (never expose it)")
    if problems:
        raise ValueError("; ".join(problems))
    return f"anon={mask(Config.SUPABASE_ANON_KEY)} service={mask(Config.SUPABASE_SERVICE_ROLE_KEY)}"


def check_api_key():
    req = urllib.request.Request(
        f"{Config.SUPABASE_URL}/auth/v1/settings",
        headers={"apikey": Config.SUPABASE_ANON_KEY},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return f"Auth API reachable (HTTP {resp.status})"
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} - the publishable key or URL is wrong") from exc


def check_sdk_clients():
    from app.extensions import get_supabase_admin, get_supabase_client

    get_supabase_client()
    admin = get_supabase_admin()
    users = admin.auth.admin.list_users(page=1, per_page=1)  # needs the secret key
    return f"supabase SDK OK, secret key accepted ({len(users)} user(s) on page 1)"


def check_database():
    from sqlalchemy import text

    from app import db

    db.init_db()  # also verifies the profiles / social_media_data tables exist
    with db.get_session() as s:
        s.execute(text("SELECT 1"))
    return "Postgres reachable, required tables present"


if __name__ == "__main__":
    print(f"Project: {Config.SUPABASE_URL or '(no SUPABASE_URL)'}")
    if step("config", check_config) and not Config.USE_SQLITE:
        step("key formats", check_key_formats)
        step("Supabase Auth API + publishable key", check_api_key)
        step("supabase SDK + secret key", check_sdk_clients)
        step("database (DATABASE_URL)", check_database)
    elif Config.USE_SQLITE:
        print("SQLite mode: nothing to check for Supabase. Set USE_SQLITE=0 to test it.")
    print("\nAll checks passed." if not failures else f"\n{failures} check(s) failed.")
    sys.exit(1 if failures else 0)
