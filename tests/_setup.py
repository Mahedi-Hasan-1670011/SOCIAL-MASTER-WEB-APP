"""
Shared test setup (Best practice: isolate the unit from external services).

Importing `database.firestore` normally needs a real Firebase service account.
Here we make the backend importable and replace that module with a fake, so
every unit test runs fast, offline and independently.
"""
import os
import sys
import types
from unittest.mock import MagicMock

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

if "database.firestore" not in sys.modules:
    fake_firestore = types.ModuleType("database.firestore")
    fake_firestore.db = MagicMock(name="fake_firestore_db")
    sys.modules["database.firestore"] = fake_firestore
