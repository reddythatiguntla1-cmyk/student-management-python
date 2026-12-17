const attendanceState = { statuses: new Map(), students: [], loaded: false };

function todayIso() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now - offset).toISOString().slice(0, 10);
}

async function loadAttendanceView() {
  await loadCourseOptions();
  const markDate = document.getElementById("markDate");
  if (!markDate.value) markDate.value = todayIso();
  markDate.max = todayIso();
  document.getElementById("historyTo").max = todayIso();
  document.getElementById("historyFrom").max = todayIso();
  await loadRoster();
}

async function loadRoster() {
  const courseId = document.getElementById("markCourse").value;
  const date = document.getElementById("markDate").value;
  const tbody = document.getElementById("rosterBody");
  attendanceState.statuses = new Map();

  if (!courseId || !date) {
    tbody.innerHTML = "";
    UI.setEmptyState("rosterEmpty", !courseId);
    document.getElementById("markSummary").innerHTML = courseId
      ? ""
      : '<span class="muted">Create a course first to mark attendance.</span>';
    updateMarkSummary();
    return;
  }

  try {
    const roster = await api.attendanceRoster({ course_id: courseId, date });
    roster.forEach((entry) => attendanceState.statuses.set(entry.student_id, entry.status));
    UI.setEmptyState("rosterEmpty", roster.length === 0);
    tbody.innerHTML = roster.map((entry) => `
      <tr data-student-id="${entry.student_id}">
        <td><span class="muted">#${entry.student_id}</span></td>
        <td><div class="person"><span class="avatar sm">${UI.escape(UI.initials(entry.student_name))}</span><strong>${UI.escape(entry.student_name)}</strong></div></td>
        <td class="status-col">
          <div class="segmented">
            <button type="button" class="seg present ${entry.status === "Present" ? "on" : ""}" data-status="Present"><i class="fa-solid fa-check"></i> Present</button>
            <button type="button" class="seg absent ${entry.status === "Absent" ? "on" : ""}" data-status="Absent"><i class="fa-solid fa-xmark"></i> Absent</button>
          </div>
        </td>
      </tr>`).join("");
    updateMarkSummary();
  } catch (error) {
    UI.showError(tbody, error);
  }
}

function setRowStatus(studentId, status) {
  attendanceState.statuses.set(studentId, status);
  const row = document.querySelector(`#rosterBody tr[data-student-id="${studentId}"]`);
  if (row) {
    row.querySelectorAll(".seg").forEach((btn) => {
      btn.classList.toggle("on", btn.dataset.status === status);
    });
  }
  updateMarkSummary();
}

function updateMarkSummary() {
  const values = [...attendanceState.statuses.values()];
  if (values.length === 0) {
    document.getElementById("markSummary").innerHTML = "";
    return;
  }
  const present = values.filter((v) => v === "Present").length;
  const absent = values.filter((v) => v === "Absent").length;
  const unmarked = values.length - present - absent;
  const pct = values.length ? ((present / values.length) * 100).toFixed(0) : 0;
  document.getElementById("markSummary").innerHTML = `
    <span class="chip"><i class="fa-solid fa-users"></i> ${values.length} enrolled</span>
    <span class="chip success"><i class="fa-solid fa-check"></i> ${present} present</span>
    <span class="chip danger"><i class="fa-solid fa-xmark"></i> ${absent} absent</span>
    <span class="chip muted-chip"><i class="fa-regular fa-circle"></i> ${unmarked} not marked</span>
    <span class="chip info"><i class="fa-solid fa-percent"></i> ${pct}% present so far</span>`;
}

async function saveRosterAttendance() {
  const courseId = Number(document.getElementById("markCourse").value);
  const date = document.getElementById("markDate").value;
  if (!courseId || !date) {
    UI.toast("Select a course and date first", "error");
    return;
  }
  const records = [...attendanceState.statuses.entries()]
    .filter(([, status]) => status)
    .map(([student_id, status]) => ({ student_id, status }));
  if (records.length === 0) {
    UI.toast("Mark at least one student as Present or Absent", "error");
    return;
  }
  const button = document.getElementById("saveAttendanceBtn");
  button.disabled = true;
  try {
    const result = await api.saveBulkAttendance({ course_id: courseId, attendance_date: date, records });
    UI.toast(`Saved attendance for ${result.saved} student${result.saved === 1 ? "" : "s"}`);
    await loadRoster();
  } catch (error) {
    UI.toast(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

async function loadHistoryFilterOptions() {
  if (attendanceState.loaded) return;
  attendanceState.students = await api.listStudents({ limit: 500 });
  UI.fillSelect(
    document.getElementById("historyStudent"),
    attendanceState.students.map((s) => ({ value: s.id, label: s.name })),
    "All students"
  );
  attendanceState.loaded = true;
}

function historyParams() {
  return {
    start_date: document.getElementById("historyFrom").value,
    end_date: document.getElementById("historyTo").value,
    course_id: document.getElementById("historyCourse").value,
    student_id: document.getElementById("historyStudent").value,
  };
}

async function loadHistory() {
  const params = historyParams();
  const summaryBody = document.getElementById("summaryBody");
  const historyBody = document.getElementById("historyBody");
  if (params.start_date && params.end_date && params.start_date > params.end_date) {
    UI.toast("'From' date must be on or before 'To' date", "error");
    return;
  }
  try {
    await loadHistoryFilterOptions();
    const [summary, records] = await Promise.all([
      api.attendanceSummary(params),
      api.listAttendance({ ...params, limit: 500 }),
    ]);

    summaryBody.innerHTML = summary.length
      ? summary.map((row) => `
          <tr>
            <td><div class="person"><span class="avatar sm">${UI.escape(UI.initials(row.student_name))}</span><strong>${UI.escape(row.student_name)}</strong></div></td>
            <td>${row.course_name ? UI.escape(row.course_name) : '<span class="muted">Unassigned</span>'}</td>
            <td>${row.present_count}</td>
            <td>${row.absent_count}</td>
            <td>${row.total_classes}</td>
            <td class="status-col">${UI.percentBar(row.attendance_percentage)}</td>
          </tr>`).join("")
      : `<tr><td colspan="6" class="muted center">No students found for these filters.</td></tr>`;

    UI.setEmptyState("historyEmpty", records.length === 0);
    historyBody.innerHTML = records.map((r) => `
      <tr>
        <td>${UI.formatDate(r.attendance_date)}</td>
        <td>${UI.escape(r.student_name)}</td>
        <td>${r.course_name ? UI.escape(r.course_name) : '<span class="muted">Unassigned</span>'}</td>
        <td>${UI.attendanceBadge(r.status)}</td>
        <td class="actions">
          <button class="icon-btn" title="Toggle status" data-action="toggle" data-id="${r.id}" data-status="${r.status}"><i class="fa-solid fa-right-left"></i></button>
          <button class="icon-btn danger" title="Delete record" data-action="delete" data-id="${r.id}"><i class="fa-solid fa-trash"></i></button>
        </td>
      </tr>`).join("");
  } catch (error) {
    UI.showError(summaryBody, error);
  }
}

async function toggleAttendance(id, currentStatus) {
  const next = currentStatus === "Present" ? "Absent" : "Present";
  try {
    await api.updateAttendance(id, { status: next });
    UI.toast(`Marked ${next}`);
    await loadHistory();
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

async function deleteAttendance(id) {
  const confirmed = await UI.confirm("Delete this attendance record?");
  if (!confirmed) return;
  try {
    await api.deleteAttendance(id);
    UI.toast("Attendance record deleted");
    await loadHistory();
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

function switchAttendanceTab(name) {
  document.querySelectorAll(".tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === name));
  document.getElementById("tab-mark").hidden = name !== "mark";
  document.getElementById("tab-history").hidden = name !== "history";
  if (name === "history") loadHistory();
}

function bindAttendanceEvents() {
  document.querySelectorAll(".tab").forEach((tab) =>
    tab.addEventListener("click", () => switchAttendanceTab(tab.dataset.tab))
  );
  document.getElementById("markCourse").addEventListener("change", loadRoster);
  document.getElementById("markDate").addEventListener("change", loadRoster);
  document.getElementById("saveAttendanceBtn").addEventListener("click", saveRosterAttendance);
  document.getElementById("markAllPresent").addEventListener("click", () => {
    document.querySelectorAll("#rosterBody tr[data-student-id]").forEach((row) =>
      setRowStatus(Number(row.dataset.studentId), "Present")
    );
  });
  document.getElementById("markAllAbsent").addEventListener("click", () => {
    document.querySelectorAll("#rosterBody tr[data-student-id]").forEach((row) =>
      setRowStatus(Number(row.dataset.studentId), "Absent")
    );
  });
  document.getElementById("rosterBody").addEventListener("click", (event) => {
    const button = event.target.closest(".seg");
    if (!button) return;
    const row = button.closest("tr");
    const studentId = Number(row.dataset.studentId);
    const current = attendanceState.statuses.get(studentId);
    const status = button.dataset.status;
    setRowStatus(studentId, current === status ? null : status);
  });

  document.getElementById("applyHistoryFilters").addEventListener("click", loadHistory);
  document.getElementById("clearHistoryFilters").addEventListener("click", () => {
    ["historyFrom", "historyTo"].forEach((id) => (document.getElementById(id).value = ""));
    ["historyCourse", "historyStudent"].forEach((id) => (document.getElementById(id).value = ""));
    loadHistory();
  });
  document.getElementById("historyBody").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const id = Number(button.dataset.id);
    if (button.dataset.action === "toggle") toggleAttendance(id, button.dataset.status);
    if (button.dataset.action === "delete") deleteAttendance(id);
  });
}
