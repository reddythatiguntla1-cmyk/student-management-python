import pytest

from backend.config import get_database_url


def test_database_url_is_built_from_postgres_parts(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "sms")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss:w/rd")
    monkeypatch.setenv("POSTGRES_DB", "student_management")
    monkeypatch.setenv("DB_HOST", "db")
    monkeypatch.setenv("DB_PORT", "5432")

    assert get_database_url() == (
        "postgresql+psycopg2://sms:p%40ss%3Aw%2Frd@db:5432/student_management"
    )


def test_explicit_database_url_takes_precedence(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://u:p@example.com:5999/custom")
    monkeypatch.setenv("POSTGRES_USER", "sms")
    monkeypatch.setenv("POSTGRES_PASSWORD", "ignored")
    monkeypatch.setenv("POSTGRES_DB", "ignored")

    assert get_database_url() == "postgresql+psycopg2://u:p@example.com:5999/custom"


def test_missing_parts_raise_error_without_leaking_values(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "sms")
    monkeypatch.setenv("POSTGRES_PASSWORD", "")
    monkeypatch.setenv("POSTGRES_DB", "student_management")

    with pytest.raises(RuntimeError) as excinfo:
        get_database_url()

    message = str(excinfo.value)
    assert "POSTGRES_PASSWORD" in message
    assert "sms" not in message
