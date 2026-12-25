/* MediBook Hospital Appointment System - Client JavaScript */

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (const raw of cookies) {
      const cookie = raw.trim();
      if (cookie.startsWith(name + "=")) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

function showToast(message, type = "success") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s";
    setTimeout(() => el.remove(), 260);
  }, 3200);
}

// Mobile navigation toggle
document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("nav-toggle");
  const links = document.getElementById("nav-links");
  const actions = document.getElementById("nav-actions");
  if (toggle && links && actions) {
    toggle.addEventListener("click", () => {
      links.classList.toggle("open");
      actions.classList.toggle("open");
    });
  }

  // Dismissible flash alerts
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".alert")?.remove());
  });

  // Demo credential quick-fill on login page
  document.querySelectorAll("[data-demo-user]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const u = document.getElementById("id_username");
      const p = document.getElementById("id_password");
      if (u && p) {
        u.value = btn.dataset.demoUser;
        p.value = btn.dataset.demoPass;
        showToast(`Filled ${btn.dataset.demoLabel} credentials — click Sign In`);
      }
    });
  });

  // Live AJAX status updates on Dashboard & Appointment List
  document.querySelectorAll("[data-status-select]").forEach((select) => {
    select.addEventListener("change", async () => {
      const apptId = select.dataset.apptId;
      const newStatus = select.value;
      const prevStatus = select.dataset.currentStatus;
      try {
        const res = await fetch(`/api/appointments/${apptId}/`, {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken") || "",
          },
          body: JSON.stringify({ status: newStatus }),
        });
        const data = await res.json();
        if (!res.ok) {
          select.value = prevStatus;
          showToast(data.error || "Could not update status", "error");
          return;
        }
        select.dataset.currentStatus = newStatus;
        const badge = document.getElementById(`status-badge-${apptId}`);
        if (badge) {
          badge.className = `badge badge-${newStatus.toLowerCase()}`;
          badge.textContent = newStatus;
        }
        showToast(`Appointment updated to ${newStatus}`);
      } catch (err) {
        select.value = prevStatus;
        showToast("Network error while updating status", "error");
      }
    });
  });

  // Interactive Time Slot Picker on Appointment Create / Edit form
  initAppointmentSlotPicker();
});

function initAppointmentSlotPicker() {
  const doctorSelect = document.getElementById("id_doctor");
  const dateInput = document.getElementById("id_appointment_date");
  const slotSelect = document.getElementById("id_time_slot");
  const slotGrid = document.getElementById("slot-grid");
  const preview = document.getElementById("doctor-preview");
  const excludeId = slotGrid?.dataset.excludeId || "";

  if (!doctorSelect || !dateInput || !slotSelect || !slotGrid) return;

  async function refreshSlots() {
    const doctorId = doctorSelect.value;
    const dateVal = dateInput.value;

    if (!doctorId || !dateVal) {
      slotGrid.innerHTML = `<span style="color:#64748b;font-size:0.86rem;">Select a doctor and date to view live slot availability.</span>`;
      if (preview) preview.style.display = "none";
      return;
    }

    slotGrid.innerHTML = `<span style="color:#64748b;font-size:0.86rem;">Checking available slots...</span>`;
    try {
      const url = `/api/slots/?doctor=${encodeURIComponent(doctorId)}&date=${encodeURIComponent(dateVal)}&exclude=${encodeURIComponent(excludeId)}`;
      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed");
      const data = await res.json();

      if (preview) {
        preview.style.display = "flex";
        preview.innerHTML = `
          <div><strong>${data.doctor}</strong> · ${data.department}</div>
          <div>Room: <strong>${data.room}</strong> · Consultation Fee: <strong>₹${data.fee}</strong></div>
        `;
      }

      const currentVal = slotSelect.value;
      slotGrid.innerHTML = "";
      data.slots.forEach((slot) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "slot-btn";
        btn.textContent = slot.label;
        btn.disabled = !slot.available;
        if (slot.value === currentVal && slot.available) {
          btn.classList.add("selected");
        }
        btn.addEventListener("click", () => {
          slotSelect.value = slot.value;
          slotGrid.querySelectorAll(".slot-btn").forEach((b) => b.classList.remove("selected"));
          btn.classList.add("selected");
        });
        slotGrid.appendChild(btn);
      });
    } catch (e) {
      slotGrid.innerHTML = `<span style="color:#be123c;font-size:0.86rem;">Unable to load live slots right now. Use the dropdown above.</span>`;
    }
  }

  doctorSelect.addEventListener("change", refreshSlots);
  dateInput.addEventListener("change", refreshSlots);
  slotSelect.addEventListener("change", () => {
    slotGrid.querySelectorAll(".slot-btn").forEach((btn) => {
      btn.classList.toggle("selected", btn.textContent === slotSelect.options[slotSelect.selectedIndex]?.text);
    });
  });

  refreshSlots();
}
