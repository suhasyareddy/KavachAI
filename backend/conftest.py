import os
import tempfile
from pathlib import Path

import pytest

import database
from telemetry import telemetry_store


# Ensure module-level `init_db()` during `from main import app` NEVER touches real scam_stats.db
_IMPORT_BOOTSTRAP_DIR = tempfile.TemporaryDirectory(prefix="kavach_pytest_boot_")
_IMPORT_BOOT_DB = Path(_IMPORT_BOOTSTRAP_DIR.name) / "bootstrap_test.db"
os.environ.setdefault("ENABLE_DB_SEED", "false")
database.set_test_database_url(f"sqlite:///{_IMPORT_BOOT_DB.resolve()}")


def pytest_sessionfinish(session, exitstatus):
    database.clear_test_database_url()
    database.dispose_all_engines()
    _IMPORT_BOOTSTRAP_DIR.cleanup()


@pytest.fixture(autouse=True)
def isolated_test_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """
    Isolate every pytest test case onto a fresh temporary SQLite database with
    zero seeded records so real `backend/scam_stats.db` is never modified.
    """
    monkeypatch.setenv("ENABLE_DB_SEED", "false")
    test_db_file = tmp_path / "isolated_scam_stats.db"
    database.set_test_database_url(f"sqlite:///{test_db_file.resolve()}")
    database.init_db(seed=False)

    # Reset in-memory session ticker between isolated tests
    with telemetry_store._lock:
        telemetry_store._next_alert_num = 1
        telemetry_store._session_ticker.clear()

    yield test_db_file

    database.clear_test_database_url()
