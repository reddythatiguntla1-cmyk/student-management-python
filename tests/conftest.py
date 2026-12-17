import os

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise RuntimeError("Set TEST_DATABASE_URL to a PostgreSQL URL before running the tests")

# Must be set before backend modules are imported, because the engine is created at import time.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SEED_SAMPLE_DATA"] = "false"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from backend.database import engine  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_tables(client):
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE attendance, students, courses RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def course(client):
    response = client.post(
        "/api/courses",
        json={"code": "cs101", "name": "Intro to Programming", "credits": 4},
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def make_student(client):
    def _make(email="asha@example.com", course_id=None, **overrides):
        payload = {
            "name": "Asha Verma",
            "email": email,
            "phone": "+91 98765 43210",
            "date_of_birth": "2002-05-14",
            "address": "12 MG Road",
            "course_id": course_id,
        }
        payload.update(overrides)
        response = client.post("/api/students", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
