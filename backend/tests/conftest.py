from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    # One client for the whole run: database connections belong to its event loop.
    with TestClient(app) as test_client:
        yield test_client