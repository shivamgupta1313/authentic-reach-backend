"""Config mode-selection tests.

config.py is loaded straight from its file (not via the app package) with a
fully controlled environment, so these tests are independent of the real .env
and never import the database layer.
"""
import importlib.util
from pathlib import Path

import pytest

CONFIG_PATH = Path(__file__).resolve().parent.parent / "app" / "config.py"

ENV_KEYS = (
    "USE_SQLITE",
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
    "DATABASE_URL",
    "FLASK_DEBUG",
    "FLASK_ENV",
)

PG = "postgresql://postgres.ref:pw@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
SB = {
    "SUPABASE_URL": "https://abc.supabase.co",
    "SUPABASE_ANON_KEY": "sb_publishable_x",
    "SUPABASE_SERVICE_ROLE_KEY": "sb_secret_x",
}


@pytest.fixture()
def load_config(monkeypatch):
    def _load(**env):
        # Set every key (empty = unset) so python-dotenv cannot fill gaps from
        # a real .env file: load_dotenv() never overrides existing variables.
        for key in ENV_KEYS:
            monkeypatch.setenv(key, "")
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        spec = importlib.util.spec_from_file_location("config_under_test", CONFIG_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.Config

    return _load


def test_no_supabase_settings_means_sqlite(load_config):
    cfg = load_config()
    assert cfg.USE_SQLITE and not cfg.supabase_configured()
    cfg.validate()


def test_explicit_sqlite_wins_even_with_supabase_settings(load_config):
    cfg = load_config(USE_SQLITE="1", DATABASE_URL=PG, **SB)
    assert cfg.USE_SQLITE
    assert not cfg.supabase_configured()  # auth must not go to Supabase either
    cfg.validate()


def test_unset_flag_with_supabase_settings_means_supabase(load_config):
    cfg = load_config(DATABASE_URL=PG, **SB)
    assert not cfg.USE_SQLITE and cfg.supabase_configured()
    cfg.validate()


def test_supabase_mode_requires_database_url(load_config):
    cfg = load_config(USE_SQLITE="0", **SB)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        cfg.validate()


def test_supabase_mode_requires_keys(load_config):
    cfg = load_config(USE_SQLITE="0", DATABASE_URL=PG)
    with pytest.raises(RuntimeError, match="SUPABASE_URL"):
        cfg.validate()


def test_database_url_placeholder_is_rejected(load_config):
    cfg = load_config(
        USE_SQLITE="0",
        DATABASE_URL="postgresql://postgres.ref:[YOUR-DB-PASSWORD]@host:5432/postgres",
        **SB,
    )
    with pytest.raises(RuntimeError, match="PLACEHOLDER"):
        cfg.validate()


def test_postgres_scheme_is_normalised(load_config):
    cfg = load_config(DATABASE_URL=PG.replace("postgresql://", "postgres://"), **SB)
    assert cfg.DATABASE_URL.startswith("postgresql://")


def test_debug_is_opt_in(load_config):
    assert load_config().DEBUG is False
    assert load_config(FLASK_ENV="development").DEBUG is False
    assert load_config(FLASK_DEBUG="1").DEBUG is True
