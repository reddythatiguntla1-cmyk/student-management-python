from sqlalchemy import text

from backend.database import engine


def test_health_reports_database_connection(client):
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_database_connection_is_postgresql(client):
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version()")).scalar_one()

    assert "PostgreSQL" in version


def test_tables_are_created(client):
    with engine.connect() as connection:
        tables = connection.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
        ).scalars().all()

    assert {"students", "courses", "attendance"} <= set(tables)


def test_frontend_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "EduCore" in response.text
