import random
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Attendance, AttendanceStatus, Course, Student

SAMPLE_COURSES = [
    {"code": "CS101", "name": "Introduction to Computer Science", "credits": 4,
     "description": "Fundamentals of programming, algorithms and problem solving."},
    {"code": "MATH201", "name": "Calculus II", "credits": 4,
     "description": "Integration techniques, series and multivariable basics."},
    {"code": "BUS110", "name": "Principles of Business", "credits": 3,
     "description": "Introduction to management, marketing and finance."},
    {"code": "ENG150", "name": "Academic Writing", "credits": 3,
     "description": "Research, argumentation and clear professional writing."},
    {"code": "PHY120", "name": "Physics for Engineers", "credits": 4,
     "description": "Mechanics, waves and thermodynamics with lab work."},
    {"code": "DS300", "name": "Data Science Methods", "credits": 3,
     "description": "Statistics, data wrangling and applied machine learning."},
]

SAMPLE_STUDENTS = [
    ("Aarav Sharma", "aarav.sharma@university.edu", "+91 98765 43210", 0, "2004-05-14", "12 MG Road, Bengaluru", True),
    ("Priya Nair", "priya.nair@university.edu", "+91 98450 11223", 0, "2003-09-02", "45 Park Street, Kolkata", True),
    ("Rohan Mehta", "rohan.mehta@university.edu", "+91 99887 66554", 1, "2004-01-27", "8 Lake View, Pune", True),
    ("Sneha Reddy", "sneha.reddy@university.edu", "+91 91234 56789", 1, "2003-11-19", "221 Jubilee Hills, Hyderabad", True),
    ("Kabir Singh", "kabir.singh@university.edu", "+91 90000 12345", 2, "2002-06-30", "17 Civil Lines, Jaipur", True),
    ("Ananya Iyer", "ananya.iyer@university.edu", "+91 98111 22334", 2, "2004-03-08", "3 Anna Nagar, Chennai", False),
    ("Vikram Patel", "vikram.patel@university.edu", "+91 97777 88990", 3, "2003-07-11", "56 CG Road, Ahmedabad", True),
    ("Meera Joshi", "meera.joshi@university.edu", "+91 96655 44332", 3, "2004-12-21", "9 FC Road, Pune", True),
    ("Arjun Das", "arjun.das@university.edu", "+91 95544 33221", 4, "2002-10-05", "100 Salt Lake, Kolkata", True),
    ("Ishita Verma", "ishita.verma@university.edu", "+91 94433 22110", 4, "2003-04-17", "27 Sector 17, Chandigarh", True),
    ("Dev Kapoor", "dev.kapoor@university.edu", "+91 93322 11009", 5, "2001-08-23", "14 Connaught Place, Delhi", True),
    ("Tara Gupta", "tara.gupta@university.edu", "+91 92211 00998", 5, "2003-02-28", "62 Hazratganj, Lucknow", False),
    ("Yash Khanna", "yash.khanna@university.edu", "+91 91100 99887", 0, "2004-05-30", "5 Model Town, Ludhiana", True),
    ("Neha Chopra", "neha.chopra@university.edu", "+91 90099 88776", 1, "2003-12-09", "33 Banjara Hills, Hyderabad", True),
    ("Siddharth Rao", "siddharth.rao@university.edu", "+91 89988 77665", 2, "2002-09-14", "70 Indiranagar, Bengaluru", True),
    ("Kavya Menon", "kavya.menon@university.edu", "+91 88877 66554", 3, "2004-07-02", "19 Marine Drive, Kochi", True),
    ("Aditya Pillai", "aditya.pillai@university.edu", "+91 87766 55443", 4, "2003-03-16", "2 Juhu Lane, Mumbai", True),
    ("Riya Banerjee", "riya.banerjee@university.edu", "+91 86655 44332", 5, "2002-11-25", "11 Ballygunge, Kolkata", True),
    ("Karan Malhotra", "karan.malhotra@university.edu", "+91 85544 33221", None, "2004-08-12", "42 Sadar Bazaar, Delhi", True),
    ("Pooja Desai", "pooja.desai@university.edu", "+91 84433 22110", 0, "2003-06-06", "88 Navrangpura, Ahmedabad", True),
]


def _school_days_back(count: int) -> list[date]:
    days: list[date] = []
    cursor = date.today() - timedelta(days=1)
    while len(days) < count:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor -= timedelta(days=1)
    return sorted(days)


def seed_sample_data(db: Session) -> bool:
    """Insert sample courses, students and attendance once. Returns True when data was inserted."""
    if db.scalar(select(func.count(Student.id))):
        return False

    courses = [Course(**data) for data in SAMPLE_COURSES]
    db.add_all(courses)
    db.flush()

    students = []
    for name, email, phone, course_index, dob, address, is_active in SAMPLE_STUDENTS:
        course_id = courses[course_index].id if course_index is not None else None
        students.append(
            Student(
                name=name,
                email=email,
                phone=phone,
                date_of_birth=date.fromisoformat(dob),
                address=address,
                is_active=is_active,
                course_id=course_id,
            )
        )
    db.add_all(students)
    db.flush()

    rng = random.Random(42)
    days = _school_days_back(10)
    for student in students:
        if student.course_id is None:
            continue
        attendance_rate = rng.uniform(0.7, 0.98)
        for day in days:
            status = AttendanceStatus.PRESENT if rng.random() < attendance_rate else AttendanceStatus.ABSENT
            db.add(Attendance(student_id=student.id, attendance_date=day, status=status))

    db.commit()
    return True
