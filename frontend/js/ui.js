const UI = {
  escape(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  },

  formatDate(value) {
    if (!value) return "—";
    const date = new Date(`${value}T00:00:00`);
    if (Number.isNaN(date.getTime())) return value;
    return date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  },

  initials(name) {
    return String(name || "?")
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0].toUpperCase())
      .join("");
  },

  statusBadge(isActive) {
    return isActive
      ? '<span class="badge badge-success">Active</span>'
      : '<span class="badge badge-muted">Inactive</span>';
  },

  attendanceBadge(status) {
    if (status === "Present") return '<span class="badge badge-success"><i class="fa-solid fa-check"></i> Present</span>';
    if (status === "Absent") return '<span class="badge badge-danger"><i class="fa-solid fa-xmark"></i> Absent</span>';
    return '<span class="badge badge-muted">Not marked</span>';
  },

  percentBar(value) {
    if (value === null || value === undefined) {
      return '<span class="muted">No records</span>';
    }
    const tone = value >= 75 ? "good" : value >= 50 ? "warn" : "bad";
    return `
      <div class="percent">
        <div class="percent-bar"><span class="percent-fill ${tone}" style="width:${Math.min(value, 100)}%"></span></div>
        <strong>${value.toFixed(1)}%</strong>
      </div>`;
  },

  toast(message, type = "success") {
    const container = document.getElementById("toasts");
    const toast = document.createElement("div");
    const icons = { success: "fa-circle-check", error: "fa-circle-exclamation", info: "fa-circle-info" };
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<i class="fa-solid ${icons[type] || icons.info}"></i><span>${UI.escape(message)}</span>`;
    container.appendChild(toast);
    setTimeout(() => toast.classList.add("hide"), 3200);
    setTimeout(() => toast.remove(), 3600);
  },

  // Opens a modal. `body` is HTML; `onSubmit(form)` runs when the form is submitted and
  // should return a promise. The modal closes on success and stays open on error.
  openModal({ title, body, submitLabel = "Save", onSubmit, size = "md", hideFooter = false }) {
    const root = document.getElementById("modalRoot");
    const footer = hideFooter
      ? ""
      : `<div class="modal-footer">
           <button type="button" class="btn btn-ghost" data-close>Cancel</button>
           <button type="submit" class="btn btn-primary" data-submit>${UI.escape(submitLabel)}</button>
         </div>`;
    root.innerHTML = `
      <div class="modal modal-${size}" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
        <div class="modal-header">
          <h2 id="modalTitle">${UI.escape(title)}</h2>
          <button type="button" class="icon-btn" data-close aria-label="Close"><i class="fa-solid fa-xmark"></i></button>
        </div>
        <form class="modal-body" novalidate>
          ${body}
          ${footer}
        </form>
      </div>`;
    root.hidden = false;
    document.body.classList.add("modal-open");

    const form = root.querySelector("form");
    const submitButton = root.querySelector("[data-submit]");
    const close = () => UI.closeModal();

    root.querySelectorAll("[data-close]").forEach((el) => el.addEventListener("click", close));
    root.addEventListener("click", (event) => {
      if (event.target === root) close();
    });

    if (onSubmit) {
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (submitButton) submitButton.disabled = true;
        try {
          await onSubmit(form);
          close();
        } catch (error) {
          UI.toast(error.message, "error");
        } finally {
          if (submitButton) submitButton.disabled = false;
        }
      });
    }

    const firstInput = root.querySelector("input, select, textarea");
    if (firstInput) firstInput.focus();
    return { form, close };
  },

  closeModal() {
    const root = document.getElementById("modalRoot");
    root.hidden = true;
    root.innerHTML = "";
    document.body.classList.remove("modal-open");
  },

  confirm(message, confirmLabel = "Delete") {
    return new Promise((resolve) => {
      UI.openModal({
        title: "Please confirm",
        size: "sm",
        hideFooter: true,
        body: `
          <div class="confirm-body">
            <div class="confirm-icon"><i class="fa-solid fa-triangle-exclamation"></i></div>
            <p>${UI.escape(message)}</p>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-ghost" data-close>Cancel</button>
            <button type="button" class="btn btn-danger" id="confirmYes">${UI.escape(confirmLabel)}</button>
          </div>`,
      });
      const root = document.getElementById("modalRoot");
      document.getElementById("confirmYes").addEventListener("click", () => {
        UI.closeModal();
        resolve(true);
      });
      root.querySelectorAll("[data-close]").forEach((el) => el.addEventListener("click", () => resolve(false)));
    });
  },

  setEmptyState(id, visible) {
    document.getElementById(id).hidden = !visible;
  },

  debounce(fn, delay = 300) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), delay);
    };
  },

  // Populates a <select> while keeping an optional placeholder option.
  fillSelect(select, options, placeholder) {
    const current = select.value;
    const head = placeholder !== undefined ? `<option value="">${UI.escape(placeholder)}</option>` : "";
    select.innerHTML = head + options.map((o) => `<option value="${UI.escape(o.value)}">${UI.escape(o.label)}</option>`).join("");
    if (current && options.some((o) => String(o.value) === current)) {
      select.value = current;
    }
  },

  showError(container, error) {
    container.innerHTML = `<tr><td colspan="99" class="error-cell"><i class="fa-solid fa-triangle-exclamation"></i> ${UI.escape(error.message)}</td></tr>`;
  },
};

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !document.getElementById("modalRoot").hidden) {
    UI.closeModal();
  }
});
