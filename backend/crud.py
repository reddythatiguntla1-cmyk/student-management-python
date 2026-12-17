from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Attendance, AttendanceStatus, Course, Student
from .schemas import CourseOut, StudentOut


def percentage(present: int, total: int) -> float | None:
    if total == 0:
        return None
    return round(present * 100 / total, 1)


def student_to_out(student: Student) -> StudentOut:
    course = student.course
    return StudentOut(
        id=student.id,
        name=student.name,
        email=student.email,
        phone=student.phone,
        course_id=student.course_id,
        course_name=course.name if course else None,
        course_code=course.code if course else None,
        date_of_birth=student.date_of_birth,
        address=student.address,
        is_active=student.is_active,
        created_at=student.created_at,
    )


def course_to_out(course: Course, student_count: int) -> CourseOut:
    return CourseOut(
        id=course.id,
        code=course.code,
        name=course.name,
        description=course.description,
        credits=course.credits,
        student_count=student_count,
    )


def get_student_or_404(db: Session, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    return student


def get_course_or_404(db: Session, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail=f"Course {course_id} not found")
    return course


def ensure_course_exists(db: Session, course_id: int | None) -> None:
    if course_id is not None and db.get(Course, course_id) is None:
        raise HTTPException(status_code=400, detail=f"Course {course_id} does not exist")


def ensure_email_available(db: Session, email: str, exclude_id: int | None = None) -> None:
    stmt = select(Student.id).where(func.lower(Student.email) == email.lower())
    if exclude_id is not None:
        stmt = stmt.where(Student.id != exclude_id)
    if db.scalar(stmt) is not None:
        raise HTTPException(status_code=409, detail=f"A student with email '{email}' already exists")


def ensure_course_code_available(db: Session, code: str, exclude_id: int | None = None) -> None:
    stmt = select(Course.id).where(func.upper(Course.code) == code.upper())
    if exclude_id is not None:
        stmt = stmt.where(Course.id != exclude_id)
    if db.scalar(stmt) is not None:
        raise HTTPException(status_code=409, detail=f"A course with code '{code}' already exists")


def commit_or_conflict(db: Session, message: str) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=message)


def student_attendance_stats(db: Session, student_id: int) -> tuple[int, int]:
    row = db.execute(
        select(
            func.count(Attendance.id),
            func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT),
        ).where(Attendance.student_id == student_id)
    ).one()
    return int(row[0]), int(row[1])


def unprocessable(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=message)
