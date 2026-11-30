"""Shared test setup. Runs before any `app` import."""
import os
import tempfile

# Isolate the SQLite DB: tests must never write into the developer's real neurocompiler.db.
_TMP = tempfile.mkdtemp(prefix="neurocompiler_test_")
os.environ["NEUROCOMPILER_DB_PATH"] = os.path.join(_TMP, "test.db")
