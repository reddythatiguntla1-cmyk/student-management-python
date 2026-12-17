from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from ..crud import (
    commit_or_conflict,
    ensure_course_exists,
    ensure_email_available,
    get_student_or_404,
    percentage,
    student_attendance_stats,
    student_to_out,
    unprocessable,
)
from ..database import get_db
from ..models import Student
from ..schemas import StudentCreate, StudentDetail, StudentOut, StudentUpdate

router = APIRouter(prefix="/students", tags=["Students"])

REQUIRED_ON_UPDATE = ("name", "email", "phone", "date_of_birth", "is_active")


def _student_query():
    return select(Student).options(joinedload(Student.course))


@router.get("", response_model=list[StudentOut])
def list_students(
    search: str | None = Query(default=None, max_length=100),
    course_id: int | None = Query(default=None, ge=1),
    status_filter: Literal["active", "inactive"] | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    stmt = _student_query().order_by(Student.name, Student.id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.where(or_(Student.name.ilike(term), Student.email.ilike(term), Student.phone.ilike(term)))
    if course_id is not None:
        stmt = stmt.where(Student.course_id == course_id)
    if status_filter == "active":
        stmt = stmt.where(Student.is_active.is_(True))
    elif status_filter == "inactive":
        stmt = stmt.where(Student.is_active.is_(False))
    students = db.scalars(stmt.offset(skip).limit(limit)).all()
    return [student_to_out(student) for student in students]


@router.post("", response_model=StudentOut, status_code=201)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    ensure_course_exists(db, payload.course_id)
    ensure_email_available(db, payload.email)
    student = Student(**payload.model_dump())
    db.add(student)
    commit_or_conflict(db, "A student with this email already exists")
    db.refresh(student)
    return student_to_out(student)


@router.get("/{student_id}", response_model=StudentDetail)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = get_student_or_404(db, student_id)
    total, present = student_attendance_stats(db, student_id)
    return StudentDetail(
        **student_to_out(student).model_dump(),
        total_classes=total,
        present_count=present,
        attendance_percentage=percentage(present, total),
    )


@router.put("/{student_id}", response_model=StudentOut)
def update_student(student_id: int, payload: StudentUpdate, db: Session = Depends(get_db)):
    student = get_student_or_404(db, student_id)
    changes = payload.model_dump(exclude_unset=True)

    for field in REQUIRED_ON_UPDATE:
        if field in changes and changes[field] is None:
            raise unprocessable(f"'{field}' cannot be empty")

    if "course_id" in changes:
        ensure_course_exists(db, changes["course_id"])
    if "email" in changes:
        ensure_email_available(db, changes["email"], exclude_id=student_id)

    for field, value in changes.items():
        setattr(student, field, value)
    commit_or_conflict(db, "A student with this email already exists")
    db.refresh(student)
    return student_to_out(student)


@router.delete("/{student_id}", status_code=204)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = get_student_or_404(db, student_id)
    db.delete(student)
    db.commit()
