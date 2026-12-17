const charts = {};

const CHART_COLORS = {
  primary: "#1d4ed8",
  primarySoft: "rgba(29, 78, 216, 0.15)",
  sky: "#0ea5e9",
};

function renderChart(id, config) {
  if (charts[id]) charts[id].destroy();
  const canvas = document.getElementById(id);
  charts[id] = new Chart(canvas, config);
}

async function loadDashboard() {
  const stats = await api.dashboard();

  document.getElementById("statTotalStudents").textContent = stats.total_students;
  document.getElementById("statInactive").textContent = `${stats.inactive_students} inactive`;
  document.getElementById("statActiveStudents").textContent = stats.active_students;
  const activePct = stats.total_students ? Math.round((stats.active_students / stats.total_students) * 100) : 0;
  document.getElementById("statActivePct").textContent = `${activePct}% of enrolled`;
  document.getElementById("statCourses").textContent = stats.total_courses;
  document.getElementById("statAttendance").textContent =
    stats.attendance_percentage === null ? "—" : `${stats.attendance_percentage.toFixed(1)}%`;
  document.getElementById("statAttendanceSub").textContent =
    `${stats.total_attendance_records} records recorded`;

  renderChart("chartCourses", {
    type: "bar",
    data: {
      labels: stats.students_by_course.map((c) => c.course),
      datasets: [{
        label: "Students",
        data: stats.students_by_course.map((c) => c.students),
        backgroundColor: CHART_COLORS.primary,
        borderRadius: 8,
        maxBarThickness: 48,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });

  renderChart("chartStatus", {
    type: "doughnut",
    data: {
      labels: ["Active", "Inactive"],
      datasets: [{
        data: [stats.active_students, stats.inactive_students],
        backgroundColor: [CHART_COLORS.primary, "#cbd5e1"],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "65%",
      plugins: { legend: { position: "bottom" } },
    },
  });

  renderChart("chartTrend", {
    type: "line",
    data: {
      labels: stats.attendance_trend.map((p) => UI.formatDate(p.date)),
      datasets: [{
        label: "Attendance %",
        data: stats.attendance_trend.map((p) => p.percentage),
        borderColor: CHART_COLORS.primary,
        backgroundColor: CHART_COLORS.primarySoft,
        fill: true,
        tension: 0.35,
        pointRadius: 4,
        pointBackgroundColor: CHART_COLORS.sky,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } } },
    },
  });
}
