const courseState = { courses: [], loaded: false };

// Shared course list used by the student and attendance views.
async function loadCourseOptions(force = false) {
  if (!courseState.loaded || force) {
    courseState.courses = await api.listCourses({ limit: 500 });
    courseState.loaded = true;
    refreshCourseFilters();
  }
  return courseState.courses;
}

function courseOptionList(courses) {
  return courses.map((c) => ({ value: c.id, label: `${c.code} – ${c.name}` }));
}

async function loadCoursesView() {
  const search = document.getElementById("courseSearch").value.trim();
  const tbody = document.getElementById("coursesBody");
  try {
    const courses = await api.listCourses({ search, limit: 500 });
    courseState.courses = courses;
    courseState.loaded = true;
    refreshCourseFilters();
    UI.setEmptyState("coursesEmpty", courses.length === 0);
    tbody.innerHTML = courses.map((c) => `
      <tr>
        <td><span class="code-tag">${UI.escape(c.code)}</span></td>
        <td><strong>${UI.escape(c.name)}</strong></td>
        <td>${c.credits}</td>
        <td><span class="count-pill"><i class="fa-solid fa-user-group"></i> ${c.student_count}</span></td>
        <td class="truncate">${UI.escape(c.description || "—")}</td>
        <td class="actions">
          <button class="icon-btn" title="View details" data-action="view" data-id="${c.id}"><i class="fa-solid fa-eye"></i></button>
          <button class="icon-btn" title="Edit" data-action="edit" data-id="${c.id}"><i class="fa-solid fa-pen"></i></button>
          <button class="icon-btn danger" title="Delete" data-action="delete" data-id="${c.id}"><i class="fa-solid fa-trash"></i></button>
        </td>
      </tr>`).join("");
  } catch (error) {
    UI.showError(tbody, error);
  }
}

function refreshCourseFilters() {
  const options = courseOptionList(courseState.courses);
  UI.fillSelect(document.getElementById("studentCourseFilter"), options, "All courses");
  UI.fillSelect(document.getElementById("historyCourse"), options, "All courses");
  UI.fillSelect(document.getElementById("markCourse"), options);
}

function courseFormBody(course = {}) {
  return `
    <div class="form-grid">
      <div class="field">
        <label for="cfCode">Course code *</label>
        <input id="cfCode" name="code" required maxlength="20" placeholder="e.g. CS101" value="${UI.escape(course.code || "")}" />
      </div>
      <div class="field">
        <label for="cfCredits">Credits *</label>
        <input id="cfCredits" name="credits" type="number" min="1" max="10" required value="${course.credits ?? 3}" />
      </div>
      <div class="field span-2">
        <label for="cfName">Course name *</label>
        <input id="cfName" name="name" required minlength="2" maxlength="120" placeholder="e.g. Introduction to Computer Science" value="${UI.escape(course.name || "")}" />
      </div>
      <div class="field span-2">
        <label for="cfDescription">Description</label>
        <textarea id="cfDescription" name="description" rows="3" maxlength="1000" placeholder="Short summary of the course">${UI.escape(course.description || "")}</textarea>
      </div>
    </div>`;
}

function readCourseForm(form) {
  const data = new FormData(form);
  return {
    code: data.get("code").trim(),
    name: data.get("name").trim(),
    description: data.get("description").trim() || null,
    credits: Number(data.get("credits")),
  };
}

function openCourseForm(id = null) {
  const isEdit = id !== null;
  const load = isEdit ? api.getCourse(id) : Promise.resolve({});
  load.then((course) => {
    UI.openModal({
      title: isEdit ? "Edit course" : "Add new course",
      submitLabel: isEdit ? "Save changes" : "Create course",
      body: courseFormBody(course),
      onSubmit: async (form) => {
        const payload = readCourseForm(form);
        if (isEdit) {
          await api.updateCourse(id, payload);
          UI.toast("Course updated");
        } else {
          await api.createCourse(payload);
          UI.toast("Course created");
        }
        await refreshCoursesEverywhere();
      },
    });
  }).catch((error) => UI.toast(error.message, "error"));
}

async function refreshCoursesEverywhere() {
  await loadCourseOptions(true);
  await loadCoursesView();
}

async function viewCourse(id) {
  try {
    const [course, students] = await Promise.all([api.getCourse(id), api.courseStudents(id)]);
    const rows = students.length
      ? students.map((s) => `
          <tr>
            <td>${s.id}</td>
            <td><div class="person"><span class="avatar sm">${UI.escape(UI.initials(s.name))}</span>${UI.escape(s.name)}</div></td>
            <td>${UI.escape(s.email)}</td>
            <td>${UI.statusBadge(s.is_active)}</td>
          </tr>`).join("")
      : `<tr><td colspan="4" class="muted center">No students enrolled yet.</td></tr>`;
    UI.openModal({
      title: `${course.code} · ${course.name}`,
      size: "lg",
      hideFooter: true,
      body: `
        <div class="detail-grid">
          <div><span class="detail-label">Credits</span><span>${course.credits}</span></div>
          <div><span class="detail-label">Enrolled students</span><span>${course.student_count}</span></div>
          <div class="span-2"><span class="detail-label">Description</span><span>${UI.escape(course.description || "No description provided.")}</span></div>
        </div>
        <h3 class="section-title"><i class="fa-solid fa-user-group"></i> Enrolled students</h3>
        <div class="table-wrap compact">
          <table class="table">
            <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Status</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-ghost" data-close>Close</button>
        </div>`,
    });
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

async function deleteCourse(id, name) {
  const confirmed = await UI.confirm(
    `Delete "${name}"? Students in this course will be kept but become unassigned, and their attendance for it is not deleted.`
  );
  if (!confirmed) return;
  try {
    await api.deleteCourse(id);
    UI.toast("Course deleted");
    await refreshCoursesEverywhere();
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

function bindCourseEvents() {
  document.getElementById("addCourseBtn").addEventListener("click", () => openCourseForm());
  document.getElementById("courseSearch").addEventListener("input", UI.debounce(loadCoursesView));
  document.getElementById("coursesBody").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const id = Number(button.dataset.id);
    if (button.dataset.action === "view") viewCourse(id);
    if (button.dataset.action === "edit") openCourseForm(id);
    if (button.dataset.action === "delete") {
      const name = button.closest("tr").querySelector("strong").textContent;
      deleteCourse(id, name);
    }
  });
}
