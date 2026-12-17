const ROUTES = {
  dashboard: { title: "Dashboard", subtitle: "Overview of students, courses and attendance", load: loadDashboard },
  students: {
    title: "Students",
    subtitle: "Manage student records, enrollment and status",
    load: async () => {
      await populateStudentFilters();
      await loadStudentsView();
    },
  },
  courses: { title: "Courses", subtitle: "Create courses and review enrolled students", load: loadCoursesView },
  attendance: {
    title: "Attendance",
    subtitle: "Mark daily attendance and review history",
    load: loadAttendanceView,
  },
};

let currentRoute = null;

function currentRouteName() {
  const name = window.location.hash.replace("#", "");
  return ROUTES[name] ? name : "dashboard";
}

async function showRoute(name) {
  const route = ROUTES[name];
  currentRoute = name;

  document.querySelectorAll(".view").forEach((view) => {
    view.hidden = view.id !== `view-${name}`;
  });
  document.querySelectorAll(".nav-link").forEach((link) => {
    link.classList.toggle("active", link.dataset.route === name);
  });
  document.getElementById("pageTitle").textContent = route.title;
  document.getElementById("pageSubtitle").textContent = route.subtitle;
  document.title = `${route.title} | EduCore`;
  closeSidebar();

  try {
    await route.load();
  } catch (error) {
    UI.toast(error.message, "error");
  }
}

function openSidebar() {
  document.getElementById("sidebar").classList.add("open");
  document.getElementById("backdrop").classList.add("visible");
}

function closeSidebar() {
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("backdrop").classList.remove("visible");
}

async function checkHealth() {
  const pill = document.getElementById("dbStatus");
  const label = pill.querySelector("span:last-child");
  try {
    const response = await fetch("/health", { cache: "no-store" });
    const body = await response.json();
    const ok = response.ok && body.status === "ok";
    pill.classList.toggle("ok", ok);
    pill.classList.toggle("bad", !ok);
    label.textContent = ok ? "Server & database online" : "Database unavailable";
  } catch (error) {
    pill.classList.add("bad");
    label.textContent = "Server unreachable";
  }
}

function bindGlobalEvents() {
  document.getElementById("menuBtn").addEventListener("click", openSidebar);
  document.getElementById("backdrop").addEventListener("click", closeSidebar);

  document.querySelectorAll("[data-goto]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = button.dataset.goto;
      const open = button.dataset.open;
      window.location.hash = target;
      if (open === "add-student") setTimeout(() => openStudentForm(), 250);
      if (open === "add-course") setTimeout(() => openCourseForm(), 250);
    });
  });

  window.addEventListener("hashchange", () => showRoute(currentRouteName()));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeSidebar();
  });
}

function setTodayLabel() {
  document.getElementById("todayLabel").textContent = new Date().toLocaleDateString(undefined, {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setTodayLabel();
  bindGlobalEvents();
  bindStudentEvents();
  bindCourseEvents();
  bindAttendanceEvents();
  checkHealth();
  setInterval(checkHealth, 30000);
  showRoute(currentRouteName());
});
