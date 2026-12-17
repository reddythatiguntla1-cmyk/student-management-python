from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..crud import percentage
from ..database import get_db
from ..models import Attendance, AttendanceStatus, Course, Student
from ..schemas import AttendanceTrendPoint, CourseBreakdown, DashboardStats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

TREND_DAYS = 14


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)):
    total_students = int(db.scalar(select(func.count(Student.id))) or 0)
    active_students = int(db.scalar(select(func.count(Student.id)).where(Student.is_active.is_(True))) or 0)
    total_courses = int(db.scalar(select(func.count(Course.id))) or 0)

    total_records, present_records = db.execute(
        select(
            func.count(Attendance.id),
            func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT),
        )
    ).one()

    course_rows = db.execute(
        select(Course.name, func.count(Student.id))
        .outerjoin(Student, Student.course_id == Course.id)
        .group_by(Course.id, Course.name)
        .order_by(func.count(Student.id).desc(), Course.name)
    ).all()
    students_by_course = [CourseBreakdown(course=name, students=int(count)) for name, count in course_rows]
    unassigned = int(db.scalar(select(func.count(Student.id)).where(Student.course_id.is_(None))) or 0)
    if unassigned:
        students_by_course.append(CourseBreakdown(course="Unassigned", students=unassigned))

    since = date.today() - timedelta(days=TREND_DAYS - 1)
    trend_rows = db.execute(
        select(
            Attendance.attendance_date,
            func.count(Attendance.id),
            func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT),
        )
        .where(Attendance.attendance_date >= since)
        .group_by(Attendance.attendance_date)
        .order_by(Attendance.attendance_date)
    ).all()
    attendance_trend = [
        AttendanceTrendPoint(
            date=day,
            percentage=percentage(int(present), int(total)) or 0.0,
            records=int(total),
        )
        for day, total, present in trend_rows
    ]

    return DashboardStats(
        total_students=total_students,
        active_students=active_students,
        inactive_students=total_students - active_students,
        total_courses=total_courses,
        attendance_percentage=percentage(int(present_records), int(total_records)),
        total_attendance_records=int(total_records),
        students_by_course=students_by_course,
        attendance_trend=attendance_trend,
    )
