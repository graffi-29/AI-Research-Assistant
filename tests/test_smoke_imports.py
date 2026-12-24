import sys
import importlib
import pytest

sys.path.insert(0, r"e:\Python\AI-Research-Assistant")

MODULES = [
    'backend.main',
    'backend.database',
    'backend.rag.groq_client',
    'backend.rag.indexer',
]


def test_imports():
    for name in MODULES:
        try:
            importlib.import_module(name)
        except Exception as e:
            pytest.fail(f"Failed to import {name}: {e}")
