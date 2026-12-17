const studentState = { timer: null };

async function loadStudentsView() {
  const tbody = document.getElementById("studentsBody");
  const params = {
    search: document.getElementById("studentSearch").value.trim(),
    course_id: document.getElementById("studentCourseFilter").value,
    status: document.getElementById("studentStatusFilter").value,
    limit: 500,
  };
  try {
    const students = await api.listStudents(params);
    UI.setEmptyState("studentsEmpty", students.length === 0);
    document.getElementById("studentsCount").textContent =
      `Showing ${students.length} student${students.length === 1 ? "" : "s"}`;
    tbody.innerHTML = students.map((s) => `
      <tr>
        <td><span class="muted">#${s.id}</span></td>
        <td>
          <div class="person">
            <span class="avatar">${UI.escape(UI.initials(s.name))}</span>
            <strong>${UI.escape(s.name)}</strong>
          </div>
        </td>
        <td>${UI.escape(s.email)}</td>
        <td>${UI.escape(s.phone)}</td>
        <td>${s.course_code ? `<span class="code-tag">${UI.escape(s.course_code)}</span>` : '<span class="muted">Unassigned</span>'}</td>
        <td>${UI.formatDate(s.date_of_birth)}</td>
        <td>${UI.statusBadge(s.is_active)}</td>
        <td class="actions">
          <button class="icon-btn" title="View details" data-action="view" data-id="${s.id}"><i class="fa-solid fa-eye"></i></button>
          <button class="icon-btn" title="Edit" data-action="edit" data-id="${s.id}"><i class="fa-solid fa-pen"></i></button>
          <button class="icon-btn danger" title="Delete" data-action="delete" data-id="${s.id}" data-name="${UI.escape(s.name)}"><i class="fa-solid fa-trash"></i></button>
        </td>
      </tr>`).join("");
  } catch (error) {
    UI.showError(tbody, error);
  }
}

function studentFormBody(student = {}, courses = []) {
  const courseOptions = courses
    .map((c) => `<option value="${c.id}" ${student.course_id === c.id ? "selected" : ""}>${UI.escape(c.code)} – ${UI.escape(c.name)}</option>`)
    .join("");
  return `
    <div class="form-grid">
      <div class="field span-2">
        <label for="sfName">Full name *</label>
        <input id="sfName" name="name" required minlength="2" maxlength="100" placeholder="e.g. Priya Sharma" value="${UI.escape(student.name || "")}" />
      </div>
      <div class="field">
        <label for="sfEmail">Email *</label>
        <input id="sfEmail" name="email" type="email" required placeholder="name@university.edu" value="${UI.escape(student.email || "")}" />
      </div>
      <div class="field">
        <label for="sfPhone">Phone *</label>
        <input id="sfPhone" name="phone" required placeholder="+91 98765 43210" value="${UI.escape(student.phone || "")}" />
      </div>
      <div class="field">
        <label for="sfCourse">Course</label>
        <select id="sfCourse" name="course_id">
          <option value="">Unassigned</option>
          ${courseOptions}
        </select>
      </div>
      <div class="field">
        <label for="sfDob">Date of birth *</label>
        <input id="sfDob" name="date_of_birth" type="date" required value="${UI.escape(student.date_of_birth || "")}" />
      </div>
      <div class="field span-2">
        <label for="sfAddress">Address</label>
        <textarea id="sfAddress" name="address" rows="2" maxlength="500" placeholder="Street, city, state, postal code">${UI.escape(student.address || "")}</textarea>
      </div>
      <label class="checkbox span-2">
        <input type="checkbox" name="is_active" ${student.is_active === false ? "" : "checked"} />
        <span>Student is active</span>
      </label>
    </div>`;
}

function readStudentForm(form) {
  const data = new FormData(form);
  return {
    name: data.get("name").trim(),
    email: data.get("email").trim(),
    phone: data.get("phone").trim(),
    course_id: data.get("course_id") ? Number(data.get("course_id")) : null,
    date_of_birth: data.get("date_of_birth"),
    address: data.get("address").trim() || null,
    is_active: form.elements.is_active.checked,
  };
}

async function openStudentForm(id = null) {
  try {
    const [courses, student] = await Promise.all([
      loadCourseOptions(true),
      id === null ? Promise.resolve({}) : api.getStudent(id),
    ]);
    UI.openModal({
      title: id === null ? "Add new student" : "Edit student",
      submitLabel: id === null ? "Add student" : "Save changes",
      size: "lg",
      body: studentFormBody(student, courses),
      onSubmit: async (form) => {
        const payload = readStudentForm(form);
        if (id === null) {
          await api.createStudent(payload);
          UI.toast("Student added successfully");
        } else {
          await api.updateStudent(id, payload);
          UI.toast("Student updated");
        }
        await refreshAfterStudentChange();
      },
    });
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

async function refreshAfterStudentChange() {
  await Promise.all([loadStudentsView(), loadCourseOptions(true)]);
}

async function viewStudent(id) {
  try {
    const student = await api.getStudent(id);
    const pct = student.attendance_percentage;
    UI.openModal({
      title: "Student profile",
      size: "lg",
      hideFooter: true,
      body: `
        <div class="profile-head">
          <span class="avatar xl">${UI.escape(UI.initials(student.name))}</span>
          <div>
            <h3>${UI.escape(student.name)}</h3>
            <p class="muted">Student #${student.id} · ${UI.statusBadge(student.is_active)}</p>
          </div>
        </div>
        <div class="detail-grid">
          <div><span class="detail-label">Email</span><span>${UI.escape(student.email)}</span></div>
          <div><span class="detail-label">Phone</span><span>${UI.escape(student.phone)}</span></div>
          <div><span class="detail-label">Course</span><span>${student.course_code ? `${UI.escape(student.course_code)} – ${UI.escape(student.course_name)}` : "Unassigned"}</span></div>
          <div><span class="detail-label">Date of birth</span><span>${UI.formatDate(student.date_of_birth)}</span></div>
          <div class="span-2"><span class="detail-label">Address</span><span>${UI.escape(student.address || "—")}</span></div>
        </div>
        <h3 class="section-title"><i class="fa-solid fa-chart-simple"></i> Attendance</h3>
        <div class="detail-grid">
          <div><span class="detail-label">Classes recorded</span><span>${student.total_classes}</span></div>
          <div><span class="detail-label">Present</span><span>${student.present_count}</span></div>
          <div><span class="detail-label">Attendance</span>${UI.percentBar(pct)}</div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-ghost" data-close>Close</button>
          <button type="button" class="btn btn-primary" id="profileEdit"><i class="fa-solid fa-pen"></i> Edit</button>
        </div>`,
    });
    document.getElementById("profileEdit").addEventListener("click", () => {
      UI.closeModal();
      openStudentForm(id);
    });
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

async function deleteStudent(id, name) {
  const confirmed = await UI.confirm(`Delete ${name}? Their attendance records will also be removed.`);
  if (!confirmed) return;
  try {
    await api.deleteStudent(id);
    UI.toast("Student deleted");
    await refreshAfterStudentChange();
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

async function populateStudentFilters() {
  const courses = await loadCourseOptions();
  refreshCourseFilters();
  return courses;
}

function bindStudentEvents() {
  document.getElementById("addStudentBtn").addEventListener("click", () => openStudentForm());
  document.getElementById("studentSearch").addEventListener("input", UI.debounce(loadStudentsView));
  document.getElementById("studentCourseFilter").addEventListener("change", loadStudentsView);
  document.getElementById("studentStatusFilter").addEventListener("change", loadStudentsView);
  document.getElementById("studentsBody").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const id = Number(button.dataset.id);
    if (button.dataset.action === "view") viewStudent(id);
    if (button.dataset.action === "edit") openStudentForm(id);
    if (button.dataset.action === "delete") deleteStudent(id, button.dataset.name);
  });
}
