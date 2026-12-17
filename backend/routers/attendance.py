from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from ..crud import (
    commit_or_conflict,
    get_course_or_404,
    get_student_or_404,
    percentage,
    unprocessable,
)
from ..database import get_db
from ..models import Attendance, AttendanceStatus, Course, Student
from ..schemas import (
    AttendanceBulkIn,
    AttendanceCreate,
    AttendanceOut,
    AttendanceSummary,
    AttendanceUpdate,
    RosterEntry,
)

router = APIRouter(prefix="/attendance", tags=["Attendance"])


def _attendance_base_stmt():
    return select(Attendance, Student.name, Course.id, Course.name).join(
        Student, Attendance.student_id == Student.id
    ).outerjoin(Course, Student.course_id == Course.id)


def _to_out(row) -> AttendanceOut:
    record, student_name, course_id, course_name = row
    return AttendanceOut(
        id=record.id,
        student_id=record.student_id,
        student_name=student_name,
        course_id=course_id,
        course_name=course_name,
        attendance_date=record.attendance_date,
        status=record.status,
    )


def _get_attendance_or_404(db: Session, attendance_id: int) -> Attendance:
    record = db.get(Attendance, attendance_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Attendance record {attendance_id} not found")
    return record


@router.get("", response_model=list[AttendanceOut])
def list_attendance(
    attendance_date: date | None = Query(default=None, alias="date"),
    start_date: date | None = None,
    end_date: date | None = None,
    course_id: int | None = Query(default=None, ge=1),
    student_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    stmt = _attendance_base_stmt().order_by(Attendance.attendance_date.desc(), Student.name)
    if attendance_date is not None:
        stmt = stmt.where(Attendance.attendance_date == attendance_date)
    if start_date is not None:
        stmt = stmt.where(Attendance.attendance_date >= start_date)
    if end_date is not None:
        stmt = stmt.where(Attendance.attendance_date <= end_date)
    if student_id is not None:
        stmt = stmt.where(Attendance.student_id == student_id)
    if course_id is not None:
        stmt = stmt.where(Student.course_id == course_id)
    rows = db.execute(stmt.offset(skip).limit(limit)).all()
    return [_to_out(row) for row in rows]


@router.post("", response_model=AttendanceOut, status_code=201)
def create_attendance(payload: AttendanceCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, payload.student_id)
    exists = db.scalar(
        select(Attendance.id).where(
            Attendance.student_id == payload.student_id,
            Attendance.attendance_date == payload.attendance_date,
        )
    )
    if exists is not None:
        raise HTTPException(
            status_code=409,
            detail="Attendance already marked for this student on this date. Use PUT to change it.",
        )
    record = Attendance(
        student_id=payload.student_id,
        attendance_date=payload.attendance_date,
        status=payload.status,
    )
    db.add(record)
    commit_or_conflict(db, "Attendance already marked for this student on this date")
    row = db.execute(_attendance_base_stmt().where(Attendance.id == record.id)).one()
    return _to_out(row)


@router.post("/bulk", status_code=200)
def save_bulk_attendance(payload: AttendanceBulkIn, db: Session = Depends(get_db)):
    """Create or update attendance for every enrolled student of a course on one date."""
    get_course_or_404(db, payload.course_id)

    student_ids = [record.student_id for record in payload.records]
    if len(set(student_ids)) != len(student_ids):
        raise unprocessable("Each student may appear only once in a bulk attendance request")

    enrolled = set(
        db.scalars(select(Student.id).where(Student.course_id == payload.course_id)).all()
    )
    not_enrolled = [sid for sid in student_ids if sid not in enrolled]
    if not_enrolled:
        raise unprocessable(f"Students {not_enrolled} are not enrolled in course {payload.course_id}")

    existing = {
        record.student_id: record
        for record in db.scalars(
            select(Attendance).where(
                Attendance.attendance_date == payload.attendance_date,
                Attendance.student_id.in_(student_ids),
            )
        ).all()
    }
    saved = 0
    for entry in payload.records:
        record = existing.get(entry.student_id)
        if record is None:
            db.add(
                Attendance(
                    student_id=entry.student_id,
                    attendance_date=payload.attendance_date,
                    status=entry.status,
                )
            )
        else:
            record.status = entry.status
        saved += 1
    commit_or_conflict(db, "Attendance was modified by another request. Please reload and try again.")
    return {"saved": saved, "course_id": payload.course_id, "attendance_date": payload.attendance_date}


@router.get("/roster", response_model=list[RosterEntry])
def get_roster(
    course_id: int = Query(ge=1),
    attendance_date: date = Query(alias="date"),
    db: Session = Depends(get_db),
):
    """Enrolled students of a course with their status for the given date (null if not marked)."""
    get_course_or_404(db, course_id)
    rows = db.execute(
        select(Student.id, Student.name, Attendance.status)
        .outerjoin(
            Attendance,
            and_(Attendance.student_id == Student.id, Attendance.attendance_date == attendance_date),
        )
        .where(Student.course_id == course_id)
        .order_by(Student.name)
    ).all()
    return [RosterEntry(student_id=sid, student_name=name, status=status) for sid, name, status in rows]


@router.get("/summary", response_model=list[AttendanceSummary])
def attendance_summary(
    course_id: int | None = Query(default=None, ge=1),
    student_id: int | None = Query(default=None, ge=1),
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    """Attendance totals and percentage per student, optionally filtered by course and date range."""
    join_conditions = [Attendance.student_id == Student.id]
    if start_date is not None:
        join_conditions.append(Attendance.attendance_date >= start_date)
    if end_date is not None:
        join_conditions.append(Attendance.attendance_date <= end_date)

    stmt = (
        select(
            Student.id,
            Student.name,
            Course.name,
            func.count(Attendance.id),
            func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT),
        )
        .outerjoin(Course, Student.course_id == Course.id)
        .outerjoin(Attendance, and_(*join_conditions))
        .group_by(Student.id, Student.name, Course.name)
        .order_by(Student.name)
    )
    if course_id is not None:
        stmt = stmt.where(Student.course_id == course_id)
    if student_id is not None:
        stmt = stmt.where(Student.id == student_id)

    summaries = []
    for sid, name, course_name, total, present in db.execute(stmt).all():
        summaries.append(
            AttendanceSummary(
                student_id=sid,
                student_name=name,
                course_name=course_name,
                total_classes=int(total),
                present_count=int(present),
                absent_count=int(total) - int(present),
                attendance_percentage=percentage(int(present), int(total)),
            )
        )
    return summaries


@router.put("/{attendance_id}", response_model=AttendanceOut)
def update_attendance(attendance_id: int, payload: AttendanceUpdate, db: Session = Depends(get_db)):
    record = _get_attendance_or_404(db, attendance_id)
    record.status = payload.status
    db.commit()
    row = db.execute(_attendance_base_stmt().where(Attendance.id == attendance_id)).one()
    return _to_out(row)


@router.delete("/{attendance_id}", status_code=204)
def delete_attendance(attendance_id: int, db: Session = Depends(get_db)):
    record = _get_attendance_or_404(db, attendance_id)
    db.delete(record)
    db.commit()
