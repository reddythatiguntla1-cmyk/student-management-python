const API_BASE = "/api";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function apiRequest(method, path, body) {
  const options = { method, headers: { Accept: "application/json" } };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(API_BASE + path, options);
  } catch (networkError) {
    throw new ApiError("Cannot reach the server. Check that the application is running.", 0);
  }
  if (response.status === 204) return null;

  let data = null;
  try {
    data = await response.json();
  } catch (parseError) {
    data = null;
  }
  if (!response.ok) {
    throw new ApiError(extractErrorMessage(data, response.status), response.status);
  }
  return data;
}

function extractErrorMessage(data, status) {
  if (!data || data.detail === undefined) {
    return `Request failed (HTTP ${status})`;
  }
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc.filter((p) => p !== "body").join(".") : "";
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join("; ");
  }
  return `Request failed (HTTP ${status})`;
}

const api = {
  dashboard: () => apiRequest("GET", "/dashboard/stats"),

  listStudents: (params = {}) => apiRequest("GET", "/students" + toQuery(params)),
  getStudent: (id) => apiRequest("GET", `/students/${id}`),
  createStudent: (data) => apiRequest("POST", "/students", data),
  updateStudent: (id, data) => apiRequest("PUT", `/students/${id}`, data),
  deleteStudent: (id) => apiRequest("DELETE", `/students/${id}`),

  listCourses: (params = {}) => apiRequest("GET", "/courses" + toQuery(params)),
  getCourse: (id) => apiRequest("GET", `/courses/${id}`),
  courseStudents: (id) => apiRequest("GET", `/courses/${id}/students`),
  createCourse: (data) => apiRequest("POST", "/courses", data),
  updateCourse: (id, data) => apiRequest("PUT", `/courses/${id}`, data),
  deleteCourse: (id) => apiRequest("DELETE", `/courses/${id}`),

  listAttendance: (params = {}) => apiRequest("GET", "/attendance" + toQuery(params)),
  attendanceRoster: (params) => apiRequest("GET", "/attendance/roster" + toQuery(params)),
  attendanceSummary: (params = {}) => apiRequest("GET", "/attendance/summary" + toQuery(params)),
  saveBulkAttendance: (data) => apiRequest("POST", "/attendance/bulk", data),
  updateAttendance: (id, data) => apiRequest("PUT", `/attendance/${id}`, data),
  deleteAttendance: (id) => apiRequest("DELETE", `/attendance/${id}`),
};

function toQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.append(key, value);
    }
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}
