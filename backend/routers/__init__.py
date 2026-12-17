from .courses import router as courses_router
from .students import router as students_router
from .attendance import router as attendance_router
from .dashboard import router as dashboard_router

__all__ = ["courses_router", "students_router", "attendance_router", "dashboard_router"]
