from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from ..crud import (
    commit_or_conflict,
    course_to_out,
    ensure_course_code_available,
    get_course_or_404,
    student_to_out,
    unprocessable,
)
from ..database import get_db
from ..models import Course, Student
from ..schemas import CourseCreate, CourseOut, CourseUpdate, StudentOut

router = APIRouter(prefix="/courses", tags=["Courses"])


def _enrollment_counts(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(Student.course_id, func.count(Student.id))
        .where(Student.course_id.is_not(None))
        .group_by(Student.course_id)
    ).all()
    return {course_id: int(count) for course_id, count in rows}


def _count_for(db: Session, course_id: int) -> int:
    return int(db.scalar(select(func.count(Student.id)).where(Student.course_id == course_id)) or 0)


@router.get("", response_model=list[CourseOut])
def list_courses(
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
):
    stmt = select(Course).order_by(Course.code)
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.where(or_(Course.code.ilike(term), Course.name.ilike(term)))
    courses = db.scalars(stmt).all()
    counts = _enrollment_counts(db)
    return [course_to_out(course, counts.get(course.id, 0)) for course in courses]


@router.post("", response_model=CourseOut, status_code=201)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)):
    ensure_course_code_available(db, payload.code)
    course = Course(**payload.model_dump())
    db.add(course)
    commit_or_conflict(db, "A course with this code already exists")
    db.refresh(course)
    return course_to_out(course, 0)


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = get_course_or_404(db, course_id)
    return course_to_out(course, _count_for(db, course_id))


@router.put("/{course_id}", response_model=CourseOut)
def update_course(course_id: int, payload: CourseUpdate, db: Session = Depends(get_db)):
    course = get_course_or_404(db, course_id)
    changes = payload.model_dump(exclude_unset=True)
    for field in ("code", "name", "credits"):
        if field in changes and changes[field] is None:
            raise unprocessable(f"'{field}' cannot be empty")
    if "code" in changes:
        ensure_course_code_available(db, changes["code"], exclude_id=course_id)
    for field, value in changes.items():
        setattr(course, field, value)
    commit_or_conflict(db, "A course with this code already exists")
    db.refresh(course)
    return course_to_out(course, _count_for(db, course_id))


@router.delete("/{course_id}", status_code=204)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = get_course_or_404(db, course_id)
    db.delete(course)
    db.commit()


@router.get("/{course_id}/students", response_model=list[StudentOut])
def list_enrolled_students(course_id: int, db: Session = Depends(get_db)):
    get_course_or_404(db, course_id)
    students = db.scalars(
        select(Student)
        .options(joinedload(Student.course))
        .where(Student.course_id == course_id)
        .order_by(Student.name)
    ).all()
    return [student_to_out(student) for student in students]
