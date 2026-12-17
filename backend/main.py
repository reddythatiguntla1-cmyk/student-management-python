import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from .config import FRONTEND_DIR, get_port, get_seed_sample_data
from .database import SessionLocal, check_connection, init_db, wait_for_database
from .routers import attendance_router, courses_router, dashboard_router, students_router
from .seed import seed_sample_data

logger = logging.getLogger("student_management")


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_database()
    init_db()
    if get_seed_sample_data():
        with SessionLocal() as db:
            if seed_sample_data(db):
                logger.info("Sample data inserted")
    yield


app = FastAPI(
    title="Student Management System",
    version="1.0.0",
    description="REST API for managing students, courses and attendance.",
    lifespan=lifespan,
)

app.include_router(students_router, prefix="/api")
app.include_router(courses_router, prefix="/api")
app.include_router(attendance_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")


@app.get("/health", tags=["Health"])
def health():
    database_ok = check_connection()
    body = {
        "status": "ok" if database_ok else "degraded",
        "database": "connected" if database_ok else "unavailable",
    }
    return JSONResponse(status_code=200 if database_ok else 503, content=body)


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(request: Request, exc: SQLAlchemyError):
    logger.exception("Database error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "A database error occurred. Please try again."})


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=get_port())
