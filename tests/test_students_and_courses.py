def test_student_crud_lifecycle(client, make_student):
    student = make_student()
    assert student["email"] == "asha@example.com"
    assert student["is_active"] is True

    detail = client.get(f"/api/students/{student['id']}")
    assert detail.status_code == 200
    assert detail.json()["attendance_percentage"] is None

    updated = client.put(f"/api/students/{student['id']}", json={"name": "Asha Rao", "is_active": False})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Asha Rao"
    assert updated.json()["is_active"] is False

    deleted = client.delete(f"/api/students/{student['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/students/{student['id']}").status_code == 404


def test_student_search_and_status_filter(client, make_student):
    make_student(email="a@example.com", name="Asha Verma")
    make_student(email="b@example.com", name="Bharat Singh", is_active=False)

    by_name = client.get("/api/students", params={"search": "bharat"}).json()
    assert [s["email"] for s in by_name] == ["b@example.com"]

    inactive = client.get("/api/students", params={"status": "inactive"}).json()
    assert [s["email"] for s in inactive] == ["b@example.com"]


def test_student_validation_and_conflicts(client, make_student):
    make_student(email="dup@example.com")

    invalid_email = client.post(
        "/api/students",
        json={"name": "Test Person", "email": "not-an-email", "phone": "+91 98765 43210", "date_of_birth": "2000-01-01"},
    )
    assert invalid_email.status_code == 422

    future_dob = client.post(
        "/api/students",
        json={"name": "Test Person", "email": "t@example.com", "phone": "+91 98765 43210", "date_of_birth": "2999-01-01"},
    )
    assert future_dob.status_code == 422

    duplicate = client.post(
        "/api/students",
        json={"name": "Other Person", "email": "DUP@example.com", "phone": "+91 98765 43210", "date_of_birth": "2000-01-01"},
    )
    assert duplicate.status_code == 409

    missing = client.get("/api/students/99999")
    assert missing.status_code == 404


def test_course_crud_and_duplicate_code(client, course):
    assert course["code"] == "CS101"

    updated = client.put(f"/api/courses/{course['id']}", json={"credits": 5})
    assert updated.status_code == 200
    assert updated.json()["credits"] == 5

    duplicate = client.post("/api/courses", json={"code": "CS101", "name": "Another Course"})
    assert duplicate.status_code == 409

    assert client.delete(f"/api/courses/{course['id']}").status_code == 204
    assert client.get(f"/api/courses/{course['id']}").status_code == 404


def test_course_lists_enrolled_students(client, course, make_student):
    make_student(email="one@example.com", course_id=course["id"])
    make_student(email="two@example.com", course_id=course["id"])
    make_student(email="free@example.com")

    enrolled = client.get(f"/api/courses/{course['id']}/students").json()
    assert sorted(s["email"] for s in enrolled) == ["one@example.com", "two@example.com"]

    listed = client.get("/api/courses").json()
    assert listed[0]["student_count"] == 2


def test_deleting_course_unassigns_students(client, course, make_student):
    student = make_student(course_id=course["id"])

    assert client.delete(f"/api/courses/{course['id']}").status_code == 204

    refreshed = client.get(f"/api/students/{student['id']}").json()
    assert refreshed["course_id"] is None
