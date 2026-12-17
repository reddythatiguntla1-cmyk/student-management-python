def mark_bulk(client, course_id, date, records):
    return client.post(
        "/api/attendance/bulk",
        json={"course_id": course_id, "attendance_date": date, "records": records},
    )


def test_single_attendance_create_and_duplicate(client, course, make_student):
    student = make_student(course_id=course["id"])
    payload = {"student_id": student["id"], "attendance_date": "2024-03-04", "status": "Present"}

    created = client.post("/api/attendance", json=payload)
    assert created.status_code == 201
    assert created.json()["status"] == "Present"
    assert created.json()["course_name"] == course["name"]

    duplicate = client.post("/api/attendance", json=payload)
    assert duplicate.status_code == 409


def test_bulk_attendance_upserts_and_rejects_non_enrolled(client, course, make_student):
    enrolled = make_student(email="in@example.com", course_id=course["id"])
    outsider = make_student(email="out@example.com")

    rejected = mark_bulk(
        client, course["id"], "2024-03-04", [{"student_id": outsider["id"], "status": "Absent"}]
    )
    assert rejected.status_code == 422

    saved = mark_bulk(client, course["id"], "2024-03-04", [{"student_id": enrolled["id"], "status": "Absent"}])
    assert saved.status_code == 200
    assert saved.json()["saved"] == 1

    mark_bulk(client, course["id"], "2024-03-04", [{"student_id": enrolled["id"], "status": "Present"}])
    records = client.get("/api/attendance", params={"course_id": course["id"]}).json()
    assert len(records) == 1
    assert records[0]["status"] == "Present"


def test_roster_shows_status_for_date(client, course, make_student):
    present = make_student(email="p@example.com", name="Present Student", course_id=course["id"])
    make_student(email="n@example.com", name="Unmarked Student", course_id=course["id"])
    mark_bulk(client, course["id"], "2024-03-04", [{"student_id": present["id"], "status": "Present"}])

    roster = client.get("/api/attendance/roster", params={"course_id": course["id"], "date": "2024-03-04"}).json()
    statuses = {entry["student_name"]: entry["status"] for entry in roster}
    assert statuses == {"Present Student": "Present", "Unmarked Student": None}


def test_summary_percentage_and_date_filter(client, course, make_student):
    student = make_student(course_id=course["id"])
    dates_and_statuses = [
        ("2024-03-01", "Present"),
        ("2024-03-02", "Present"),
        ("2024-03-03", "Absent"),
        ("2024-03-10", "Absent"),
    ]
    for date, status in dates_and_statuses:
        assert client.post(
            "/api/attendance",
            json={"student_id": student["id"], "attendance_date": date, "status": status},
        ).status_code == 201

    overall = client.get("/api/attendance/summary", params={"course_id": course["id"]}).json()
    assert overall[0]["total_classes"] == 4
    assert overall[0]["attendance_percentage"] == 50.0

    march_first_week = client.get(
        "/api/attendance/summary",
        params={"course_id": course["id"], "start_date": "2024-03-01", "end_date": "2024-03-03"},
    ).json()
    assert march_first_week[0]["total_classes"] == 3
    assert march_first_week[0]["attendance_percentage"] == 66.7

    filtered = client.get("/api/attendance", params={"date": "2024-03-10"}).json()
    assert [r["status"] for r in filtered] == ["Absent"]


def test_attendance_update_and_delete(client, make_student):
    student = make_student()
    record = client.post(
        "/api/attendance",
        json={"student_id": student["id"], "attendance_date": "2024-03-04", "status": "Absent"},
    ).json()

    updated = client.put(f"/api/attendance/{record['id']}", json={"status": "Present"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "Present"

    assert client.delete(f"/api/attendance/{record['id']}").status_code == 204
    assert client.delete(f"/api/attendance/{record['id']}").status_code == 404


def test_future_attendance_date_is_rejected(client, make_student):
    student = make_student()
    response = client.post(
        "/api/attendance",
        json={"student_id": student["id"], "attendance_date": "2999-01-01", "status": "Present"},
    )
    assert response.status_code == 422
