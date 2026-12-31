"""Never let a local test run open the developer's actual database or cloud services."""
import os
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

_test_data = TemporaryDirectory(prefix="opspilot-tests-")
_test_db = Path(_test_data.name) / "tests.db"
os.environ.update({
    "OPSPILOT_DATABASE_URL": f"sqlite:///{_test_db.as_posix()}",
    "OPSPILOT_DB_PATH": str(_test_db),
    "OPSPILOT_AWS_MODE": "disabled",
    "OPSPILOT_KUBE_MODE": "disabled",
    "OPSPILOT_LLM_ENABLED": "false",
    "OPSPILOT_RAG_ENABLED": "false",
    "AWS_EC2_METADATA_DISABLED": "true",
    "PYTHON_DOTENV_DISABLED": "1",
})


def pytest_sessionfinish(session, exitstatus):
    # Release SQLite file handles before removing temporary files on Windows.
    database = sys.modules.get("backend.database")
    if database is not None:
        database.engine.dispose()
    _test_data.cleanup()
