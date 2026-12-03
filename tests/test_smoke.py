"""İskelet testi: tüm modüller import edilebiliyor mu?"""

import importlib

import pytest

MODULES = [
    "app.config",
    "app.llm_client",
    "app.prompts",
    "app.history",
    "app.storage",
    "app.metrics",
    "app.rag.loader",
    "app.rag.indexer",
    "app.rag.retriever",
]


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name):
    importlib.import_module(name)
