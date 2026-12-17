# EduCore – Student Management System

A full-stack student management application built with **FastAPI**, **PostgreSQL**, **SQLAlchemy**, and a vanilla **HTML/CSS/JavaScript** admin dashboard. It is containerised with **Docker** and ready to deploy to **Applyn Cloud**.

## Features

- **Dashboard** – total/active students, total courses, attendance rate, and charts (students per course, status split, 14-day attendance trend).
- **Students** – add, edit, delete, view details (with attendance stats), search, and filter by course or status. Fields: ID, name, email, phone, course, date of birth, address.
- **Courses** – add, edit, delete, view, and list enrolled students.
- **Attendance** – mark Present/Absent for a course roster, view history, filter by date range/course/student, and see attendance percentage per student.
- **API** – REST endpoints under `/api`, input validation, and proper error responses (404, 409, 422). Health check at `GET /health`.
- **Sample data** – 6 courses, 20 students, and 10 days of attendance are seeded on first start when the database is empty.

## Project structure

```
backend/            FastAPI app: config, database, models, schemas, crud, seed, routers/
frontend/           Single-page dashboard (index.html, css/, js/)
tests/              pytest suite (API, CRUD, attendance, database connection)
requirements.txt    Python dependencies
Dockerfile          Container image for the app (listens on 0.0.0.0, reads PORT)
docker-compose.yml  App + PostgreSQL 16 for local/container runs
.env.example        Template for environment variables (copy to .env)
.gitignore
README.md
```

## Configuration

All configuration comes from environment variables. Nothing secret is stored in the repository.

| Variable            | Required | Default     | Description                                                                                          |
| ------------------- | -------- | ----------- | ---------------------------------------------------------------------------------------------------- |
| `DATABASE_URL`      | no       | –           | Full SQLAlchemy URL, e.g. `postgresql+psycopg2://user:pass@host:5432/db`. Takes precedence if set.   |
| `POSTGRES_USER`     | yes*     | –           | Database user (*used to build `DATABASE_URL` when it is not set)                                     |
| `POSTGRES_PASSWORD` | yes*     | –           | Database password (URL-encoded automatically, so special characters are fine)                        |
| `POSTGRES_DB`       | yes*     | –           | Database name                                                                                        |
| `DB_HOST`           | no       | `localhost` | Database host when building the URL. Use `db` inside Docker Compose (set automatically there)        |
| `DB_PORT`           | no       | `5432`      | Database port when building the URL. Use the host port published by compose (default `5434`)         |
| `PORT`              | no       | `8000`      | Port the server listens on (Applyn Cloud injects this)                                               |
| `SEED_SAMPLE_DATA`  | no       | `true`      | Seed sample courses, students, and attendance when the DB is empty                                   |
| `APP_PORT`          | compose  | `8000`      | Host port for the web app in Docker Compose                                                          |
| `DB_HOST_PORT`      | compose  | `5434`      | Host port for the database in Docker Compose (for running the app directly on Windows)               |

Copy the template and edit it:

```bash
cp .env.example .env
```

Set real passwords in `.env` only. `.env` is git-ignored.

## Run locally (without Docker)

Requires Python 3.12+ and a running PostgreSQL server.

```bash
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1
# macOS/Linux:         source .venv/bin/activate
pip install -r requirements.txt

# Create a database, then point DATABASE_URL at it
# (or set the variable in .env; the app loads .env automatically)
export DATABASE_URL="postgresql+psycopg2://sms:your_password@localhost:5432/student_management"
python -m backend.main
```

Open http://localhost:8000 for the dashboard, http://localhost:8000/docs for the interactive API docs, and http://localhost:8000/health for the health check.

## Run with Docker Compose

```bash
cp .env.example .env      # then set POSTGRES_PASSWORD and other values
docker compose up --build
```

- Dashboard: http://localhost:8000 (or the value of `APP_PORT` if set)
- The database is stored in the `pgdata` volume and is not published to the host.
- Stop with `docker compose down` (add `-v` to delete data).

If port 8000 is already in use on your machine, set `APP_PORT` in `.env` to another port (for example `8765`).

## Tests

The tests need a PostgreSQL database that they can freely truncate. Do not point them at production data.

```bash
# Example using the compose database on a host port, or any disposable PostgreSQL
export TEST_DATABASE_URL="postgresql+psycopg2://sms:your_password@localhost:5432/student_test"
pytest -q
```

Coverage: health and database connection, table creation, frontend serving, student CRUD and validation, duplicate detection, course CRUD and enrollment, attendance create/update/delete, bulk marking, roster, percentage summary, and date filtering.

## API overview

| Method | Path                              | Purpose                                              |
| ------ | --------------------------------- | ---------------------------------------------------- |
| GET    | `/health`                         | Liveness and database connectivity (200 / 503)       |
| GET    | `/api/dashboard/stats`            | Dashboard statistics and chart data                  |
| GET    | `/api/students`                   | List with `search`, `course_id`, `status`, paging    |
| POST   | `/api/students`                   | Create student (201)                                 |
| GET    | `/api/students/{id}`              | Student detail with attendance stats                 |
| PUT    | `/api/students/{id}`              | Update student                                       |
| DELETE | `/api/students/{id}`              | Delete student (204)                                 |
| GET    | `/api/courses`                    | List courses with enrolled counts                    |
| POST   | `/api/courses`                    | Create course (201)                                  |
| GET    | `/api/courses/{id}`               | Course detail                                        |
| GET    | `/api/courses/{id}/students`      | Students enrolled in a course                        |
| PUT    | `/api/courses/{id}`               | Update course                                        |
| DELETE | `/api/courses/{id}`               | Delete course (students are unassigned)              |
| POST   | `/api/attendance`                 | Mark one record (409 if already marked for that day) |
| POST   | `/api/attendance/bulk`            | Save a course roster for a date (upsert)             |
| GET    | `/api/attendance/roster`          | Enrolled students with status for a course and date  |
| GET    | `/api/attendance`                 | History with `date`, date range, course, student     |
| GET    | `/api/attendance/summary`         | Attendance percentage per student                    |
| PUT    | `/api/attendance/{id}`            | Change a record's status                             |
| DELETE | `/api/attendance/{id}`            | Delete a record                                      |

Interactive docs are available at `/docs`.

## Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit: Student Management System"
git branch -M main
git remote add origin https://github.com/<your-user>/student-management-python.git
git push -u origin main
```

`.env`, `.venv/`, and cache folders are excluded by `.gitignore`. Verify with `git status` before pushing.

## Deploy to Applyn Cloud

I could not access Applyn Cloud documentation while writing this project, so the steps below are general. Check the current Applyn Cloud dashboard for exact menu names.

1. **Create a PostgreSQL database** in Applyn Cloud and note its connection string.
2. **Create a web service** from your GitHub repository. Choose Docker as the build method so it uses the root `Dockerfile`.
3. **Set environment variables** in the service settings (do not put them in the repository):
   - `DATABASE_URL` = the PostgreSQL connection string, using the `postgresql+psycopg2://` scheme
   - `SEED_SAMPLE_DATA` = `true` for the first deploy (set to `false` afterwards if you do not want demo data)
4. **Port:** the app listens on `0.0.0.0` and reads `PORT`. If the platform provides `PORT`, it is used automatically. Otherwise it defaults to `8000`.
5. **Health check:** point it to `/health`.
6. Deploy, then open the public URL and confirm the dashboard loads and `/health` returns `{"status":"ok","database":"connected"}`.

## Notes

- Attendance is recorded per student and course roster. A record's course is the student's current course.
- Deleting a student also deletes their attendance records. Deleting a course keeps its students and unassigns them.
- The dashboard loads Chart.js and Font Awesome from public CDNs, so charts and icons need internet access.
