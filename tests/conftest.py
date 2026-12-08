import os
import sys
import tempfile

import pytest

# Make `modules` importable and keep every test run away from the real database / session files.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="gender-tests-"), "members.db")
os.environ.setdefault("GEMINI_API_KEY", "test-key-not-real")
os.environ.setdefault("API_ID", "12345")
os.environ.setdefault("API_HASH", "0123456789abcdef0123456789abcdef")


@pytest.fixture(autouse=True)
def _empty_member_table():
    """The module-level db singleton shares its database with every test on the same leg."""
    from gender_analyzer.infrastructure.database import db

    db.delete_all_members()
