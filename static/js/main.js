/* =====================================================================
   HirePulse Job Portal — Vanilla JavaScript Interactions
   Handles mobile nav, alerts, password toggle, PDF upload preview,
   client-side validation, character counters, modals, and AJAX updates.
   ===================================================================== */

(function () {
  "use strict";

  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) {
      return parts.pop().split(";").shift();
    }
    return "";
  }

  function showToast(message, type = "info") {
    let container = document.querySelector(".toast-container");
    if (!container) {
      container = document.createElement("div");
      container.className = "toast-container";
      document.body.appendChild(container);
    }
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.25s ease";
      setTimeout(() => toast.remove(), 260);
    }, 3600);
  }

  document.addEventListener("DOMContentLoaded", () => {
    // 1. Mobile navigation toggle
    const navToggle = document.getElementById("navToggle");
    const navMenu = document.getElementById("navMenu");
    if (navToggle && navMenu) {
      navToggle.addEventListener("click", () => {
        const isOpen = navMenu.classList.toggle("open");
        navToggle.setAttribute("aria-expanded", String(isOpen));
      });
    }

    // 2. Dismissible alert banners + auto-fade non-error alerts
    document.querySelectorAll(".alert").forEach((alert) => {
      const closeBtn = alert.querySelector(".alert-close");
      const dismiss = () => {
        alert.style.opacity = "0";
        alert.style.transform = "translateY(-6px)";
        setTimeout(() => alert.remove(), 250);
      };
      if (closeBtn) {
        closeBtn.addEventListener("click", dismiss);
      }
      if (!alert.classList.contains("alert-danger")) {
        setTimeout(dismiss, 6500);
      }
    });

    // 3. Password show/hide toggle
    document.querySelectorAll('input[type="password"]').forEach((input) => {
      if (input.dataset.toggleAttached) return;
      input.dataset.toggleAttached = "1";
      const wrapper = document.createElement("div");
      wrapper.className = "password-wrap";
      input.parentNode.insertBefore(wrapper, input);
      wrapper.appendChild(input);

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "password-toggle";
      btn.textContent = "Show";
      btn.setAttribute("aria-label", "Toggle password visibility");
      btn.addEventListener("click", () => {
        const hidden = input.type === "password";
        input.type = hidden ? "text" : "password";
        btn.textContent = hidden ? "Hide" : "Show";
      });
      wrapper.appendChild(btn);
    });

    // 4. Character counters for long textareas
    document.querySelectorAll("textarea[data-char-limit]").forEach((textarea) => {
      const limit = parseInt(textarea.dataset.charLimit, 10);
      if (!limit) return;
      const counter = document.createElement("div");
      counter.className = "char-counter";
      textarea.parentNode.appendChild(counter);

      const updateCount = () => {
        const len = textarea.value.length;
        counter.textContent = `${len} / ${limit} characters`;
        counter.style.color = len > limit ? "#e11d48" : "";
      };
      textarea.addEventListener("input", updateCount);
      updateCount();
    });

    // 5. Drag-and-drop PDF upload validation & filename preview
    document.querySelectorAll("[data-pdf-dropzone]").forEach((zone) => {
      const input = zone.querySelector('input[type="file"]');
      const preview = zone.parentElement.querySelector("[data-pdf-preview]");
      const maxBytes = 5 * 1024 * 1024;
      if (!input) return;

      const handleFile = (file) => {
        if (!file) return;
        const isPdf = file.name.toLowerCase().endsWith(".pdf");
        if (!isPdf) {
          input.value = "";
          if (preview) {
            preview.hidden = false;
            preview.style.background = "#fff1f2";
            preview.style.borderColor = "#fecdd3";
            preview.textContent = "Invalid file type. Please choose a PDF (.pdf) resume.";
          }
          showToast("Only PDF files (.pdf) are allowed.", "error");
          return;
        }
        if (file.size > maxBytes) {
          input.value = "";
          if (preview) {
            preview.hidden = false;
            preview.style.background = "#fff1f2";
            preview.style.borderColor = "#fecdd3";
            preview.textContent = "File is too large. Maximum allowed size is 5 MB.";
          }
          showToast("Resume cannot exceed 5 MB.", "error");
          return;
        }
        if (preview) {
          const sizeKb = (file.size / 1024).toFixed(1);
          preview.hidden = false;
          preview.style.background = "";
          preview.style.borderColor = "";
          preview.innerHTML = `<span><strong>Selected PDF:</strong> ${file.name} (${sizeKb} KB)</span><span class="badge badge-active">Ready</span>`;
        }
      };

      input.addEventListener("change", () => handleFile(input.files[0]));

      ["dragenter", "dragover"].forEach((evtName) => {
        zone.addEventListener(evtName, (e) => {
          e.preventDefault();
          zone.classList.add("dragover");
        });
      });
      ["dragleave", "drop"].forEach((evtName) => {
        zone.addEventListener(evtName, (e) => {
          e.preventDefault();
          zone.classList.remove("dragover");
        });
      });
      zone.addEventListener("drop", (e) => {
        if (e.dataTransfer.files && e.dataTransfer.files.length) {
          input.files = e.dataTransfer.files;
          handleFile(e.dataTransfer.files[0]);
        }
      });
    });

    // 6. Confirmation modal for destructive POST actions
    const modal = document.getElementById("confirmModal");
    const modalMsg = document.getElementById("confirmModalMessage");
    const modalAccept = document.getElementById("confirmModalAccept");
    const modalCancel = document.getElementById("confirmModalCancel");
    let pendingForm = null;

    if (modal && modalMsg && modalAccept && modalCancel) {
      document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (e) => {
          if (form.dataset.confirmed === "1") return;
          e.preventDefault();
          pendingForm = form;
          modalMsg.textContent = form.dataset.confirm;
          modal.classList.add("open");
        });
      });

      modalCancel.addEventListener("click", () => {
        modal.classList.remove("open");
        pendingForm = null;
      });
      modal.addEventListener("click", (e) => {
        if (e.target === modal) {
          modal.classList.remove("open");
          pendingForm = null;
        }
      });
      modalAccept.addEventListener("click", () => {
        if (pendingForm) {
          pendingForm.dataset.confirmed = "1";
          pendingForm.submit();
        }
      });
    }

    // 7. Recruiter inline AJAX status updates on applicants table
    document.querySelectorAll("[data-ajax-status]").forEach((select) => {
      select.addEventListener("change", async () => {
        const url = select.dataset.url;
        const badgeTarget = document.getElementById(select.dataset.badgeId);
        const csrfToken = getCookie("csrftoken") || select.dataset.csrf;
        const body = new URLSearchParams({ status: select.value });

        select.disabled = true;
        try {
          const response = await fetch(url, {
            method: "POST",
            headers: {
              "Content-Type": "application/x-www-form-urlencoded",
              "X-CSRFToken": csrfToken,
              "X-Requested-With": "XMLHttpRequest",
            },
            body: body.toString(),
          });
          const data = await response.json();
          if (!response.ok || !data.ok) {
            throw new Error(data.error || "Could not update status.");
          }
          if (badgeTarget) {
            badgeTarget.className = `badge badge-${data.status_css}`;
            badgeTarget.textContent = data.status_label;
          }
          showToast(data.message, "success");
        } catch (err) {
          showToast(err.message || "Update failed. Please try again.", "error");
        } finally {
          select.disabled = false;
        }
      });
    });

    // 8. Auto-submit sort selector on job listing page
    document.querySelectorAll("[data-auto-submit]").forEach((el) => {
      el.addEventListener("change", () => {
        if (el.form) el.form.submit();
      });
    });
  });
})();
