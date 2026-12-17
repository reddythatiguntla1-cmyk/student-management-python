import re
from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from .models import AttendanceStatus

PHONE_PATTERN = re.compile(r"\+?[0-9][0-9 \-()]{6,18}")
NAME_PATTERN = re.compile(r"[A-Za-z\u00C0-\u024F][A-Za-z\u00C0-\u024F .'\-]*")
COURSE_CODE_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-]{1,19}")


def _check_name(value: str) -> str:
    if not NAME_PATTERN.fullmatch(value):
        raise ValueError("Name may only contain letters, spaces, dots, apostrophes and hyphens")
    return value


def _check_phone(value: str) -> str:
    if not PHONE_PATTERN.fullmatch(value):
        raise ValueError("Phone must be 7-20 characters: digits, spaces, +, - or parentheses")
    return value


def _check_birth_date(value: date) -> date:
    if value > date.today():
        raise ValueError("Date of birth cannot be in the future")
    if value.year < 1900:
        raise ValueError("Date of birth is not realistic")
    return value


def _check_not_future(value: date) -> date:
    if value > date.today():
        raise ValueError("Attendance date cannot be in the future")
    return value


def _check_course_code(value: str) -> str:
    value = value.upper()
    if not COURSE_CODE_PATTERN.fullmatch(value):
        raise ValueError("Course code must be 2-20 letters, digits or hyphens")
    return value


def _lower(value: str) -> str:
    return value.lower()


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=100),
    AfterValidator(_check_name),
]
Email = Annotated[EmailStr, AfterValidator(_lower)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=7, max_length=20), AfterValidator(_check_phone)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
CourseCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=20),
    AfterValidator(_check_course_code),
]
CourseName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]


class StudentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: Name
    email: Email
    phone: Phone
    course_id: int | None = Field(default=None, ge=1)
    date_of_birth: Annotated[date, AfterValidator(_check_birth_date)]
    address: Address | None = None
    is_active: bool = True


class StudentUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: Name | None = None
    email: Email | None = None
    phone: Phone | None = None
    course_id: int | None = Field(default=None, ge=1)
    date_of_birth: Annotated[date, AfterValidator(_check_birth_date)] | None = None
    address: Address | None = None
    is_active: bool | None = None


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str
    course_id: int | None
    course_name: str | None = None
    course_code: str | None = None
    date_of_birth: date
    address: str | None
    is_active: bool
    created_at: datetime | None = None


class StudentDetail(StudentOut):
    total_classes: int = 0
    present_count: int = 0
    attendance_percentage: float | None = None


class CourseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    code: CourseCode
    name: CourseName
    description: Description | None = None
    credits: int = Field(default=3, ge=1, le=10)


class CourseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    code: CourseCode | None = None
    name: CourseName | None = None
    description: Description | None = None
    credits: int | None = Field(default=None, ge=1, le=10)


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: str | None
    credits: int
    student_count: int = 0


class AttendanceRecordIn(BaseModel):
    student_id: int = Field(ge=1)
    status: AttendanceStatus


class AttendanceCreate(AttendanceRecordIn):
    attendance_date: Annotated[date, AfterValidator(_check_not_future)]


class AttendanceUpdate(BaseModel):
    status: AttendanceStatus


class AttendanceBulkIn(BaseModel):
    course_id: int = Field(ge=1)
    attendance_date: Annotated[date, AfterValidator(_check_not_future)]
    records: list[AttendanceRecordIn] = Field(min_length=1)


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    student_name: str
    course_id: int | None
    course_name: str | None
    attendance_date: date
    status: AttendanceStatus


class RosterEntry(BaseModel):
    student_id: int
    student_name: str
    status: AttendanceStatus | None


class AttendanceSummary(BaseModel):
    student_id: int
    student_name: str
    course_name: str | None
    total_classes: int
    present_count: int
    absent_count: int
    attendance_percentage: float | None


class CourseBreakdown(BaseModel):
    course: str
    students: int


class AttendanceTrendPoint(BaseModel):
    date: date
    percentage: float
    records: int


class DashboardStats(BaseModel):
    total_students: int
    active_students: int
    inactive_students: int
    total_courses: int
    attendance_percentage: float | None
    total_attendance_records: int
    students_by_course: list[CourseBreakdown]
    attendance_trend: list[AttendanceTrendPoint]
