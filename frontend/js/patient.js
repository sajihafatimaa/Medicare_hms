(function () {
  const api = window.MediCareAPI;
  if (!api) return;
  if (!api.isLoggedIn()) {
    location.replace("../pages/login.html");
    return;
  }

  const $ = (sel, root = document) => root.querySelector(sel);
  const text = v => (v === null || v === undefined || v === "" ? "—" : String(v));
  const money = v => (v === null || v === undefined || v === "" ? "—" : "Rs " + Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
  const fmtDate = v => (v ? String(v).slice(0, 10) : "—");
  const fmtTime = v => (v ? String(v).slice(0, 5) : "—");
  const displayDoctor = name => (/^dr\.?\s/i.test(String(name || "")) ? String(name) : `Dr. ${name}`);
  const todayIso = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  };

  function el(tag, attrs = {}, ...kids) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : v);
    }
    kids.flat().forEach(kid => {
      if (kid !== null && kid !== undefined) {
        node.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
      }
    });
    return node;
  }

  const GOOD = ["Approved", "Paid", "Completed"];
  const WARN = ["Pending", "Partial"];
  const BAD = ["Rejected", "Cancelled", "Unpaid"];
  function pill(val) {
    const cls = GOOD.includes(val) ? "c-green" : WARN.includes(val) ? "c-orange" : BAD.includes(val) ? "c-red" : "c-blue";
    return el("span", { class: `pill ${cls}`, text: val || "—" });
  }

  function showStatus(node, msg, isError = false) {
    if (!node) return;
    node.textContent = msg;
    node.setAttribute("role", isError ? "alert" : "status");
    node.style.cssText = msg
      ? `padding:${isError ? "10px 14px" : "0"};margin-bottom:12px;border-radius:8px;background:${isError ? "#fff0f0" : "transparent"};color:${isError ? "#9b2525" : "#6b7589"}`
      : "";
  }

  function showConfirmModal(title, message, okLabel = "Confirm", danger = false) {
    return new Promise(resolve => {
      const root = el("div", { class: "modal", style: "display:flex" });
      const close = val => { root.remove(); resolve(val); };
      root.append(
        el("div", { class: "modal-bg", onclick: () => close(false) }),
        el("div", { class: "modal-box confirm" },
          danger ? el("div", { class: "warn-icon", text: "!" }) : null,
          el("h2", { text: title }),
          el("p", { text: message }),
          el("div", { class: "modal-actions" },
            el("button", { class: "btn btn-light", type: "button", text: "Keep", onclick: () => close(false) }),
            el("button", { class: `btn${danger ? " btn-danger" : ""}`, type: "button", text: okLabel, onclick: () => close(true) })
          )
        )
      );
      document.body.append(root);
    });
  }

  function showBillItemsModal(bill) {
    const box = el("div", { class: "modal-box", style: "width:660px" });
    const root = el("div", { class: "modal c-orange", style: "display:flex" },
      el("div", { class: "modal-bg", onclick: () => root.remove() }),
      box
    );
    const itemsTable = el("table", {},
      el("thead", {}, el("tr", {}, ["Description", "Qty", "Unit Price", "Total"].map(h => el("th", { text: h })))),
      el("tbody", {}, ...(bill.items || []).map(item =>
        el("tr", {},
          el("td", { text: item.description }),
          el("td", { text: String(item.quantity) }),
          el("td", { text: money(item.unit_price) }),
          el("td", { text: money(item.line_total) })
        )
      ))
    );
    const payments = bill.payments || [];
    const paymentsBlock = payments.length
      ? el("div", { style: "margin-top:16px" },
          el("h3", { style: "font-size:14px;margin-bottom:8px", text: "Payments received" }),
          el("div", { class: "table-wrap c-green" },
            el("table", {},
              el("thead", {}, el("tr", {}, ["Date", "Method", "Amount", "Reference"].map(h => el("th", { text: h })))),
              el("tbody", {}, ...payments.map(pm =>
                el("tr", {},
                  el("td", { text: fmtDate(pm.payment_date) }),
                  el("td", { text: text(pm.method) }),
                  el("td", { text: money(pm.amount) }),
                  el("td", { text: text(pm.reference) })
                )
              ))
            )
          )
        )
      : el("p", { style: "margin-top:14px;font-size:13px;color:#6b7589", text: "No payments recorded on this bill yet." });

    box.append(
      el("h2", { text: `${bill.bill_number} — Details` }),
      el("p", { style: "color:#6b7589;margin-bottom:12px", text: bill.description || "Hospital bill" }),
      el("div", { class: "table-wrap c-orange" }, itemsTable),
      el("div", { style: "margin-top:14px;display:grid;grid-template-columns:repeat(2,1fr);gap:6px;font-size:13px" },
        el("div", { text: `Subtotal: ${money(bill.subtotal)}` }),
        el("div", { text: `Discount: ${money(bill.discount)}` }),
        el("div", { text: `Tax: ${money(bill.tax)}` }),
        el("div", { text: `Total: ${money(bill.total_amount)}` }),
        el("div", { text: `Paid: ${money(bill.paid_amount)}` }),
        el("div", { style: "font-weight:700", text: `Balance: ${money(bill.balance)}` })
      ),
      paymentsBlock,
      el("div", { class: "modal-actions" },
        el("button", { class: "btn btn-light", type: "button", text: "Close", onclick: () => root.remove() })
      )
    );
    document.body.append(root);
  }

  let currentPageMap = { appointments: 1, bills: 1, prescriptions: 1 };
  let apptStatusFilter = "";
  let catalogLoaded = false;
  let departments = [];
  let doctors = [];
  let isBooking = false;

  async function refreshDashboardSummary() {
    try {
      const dash = await api.get("/patient/dashboard/");
      const data = dash.data || dash;
      const p = data.patient || {};
      const s = data.summary || {};

      const fullName = p.full_name || "Patient";
      $("#patient-greeting").textContent = `Welcome, ${fullName}`;
      $("#patient-code-label").textContent = `Patient ID: ${p.code || "—"}`;
      $("#patient-name").textContent = fullName;
      $("#patient-id-badge").textContent = `Patient ID: ${p.code || "—"}`;
      $("#patient-avatar").textContent = fullName.split(/\s+/).slice(0, 2).map(x => x[0]).join("").toUpperCase() || "PT";

      $("#bp-name").textContent = text(fullName);
      $("#bp-code").textContent = text(p.code);
      $("#bp-phone").textContent = text(p.phone);
      $("#bp-email").textContent = text(p.email);
      $("#bp-gender").textContent = text(p.gender);

      const counts = {
        appointments: s.total_appointments || 0,
        bills: s.total_bills || 0,
        prescriptions: s.total_prescriptions || 0,
      };
      Object.entries(counts).forEach(([k, v]) => {
        const badge = document.getElementById(`count-${k}`);
        if (badge) {
          badge.textContent = String(v);
          badge.hidden = v === 0;
        }
      });
    } catch (error) {
      showStatus($("#patient-status"), `Could not refresh account summary: ${error.message}`, true);
    }
  }

  async function cancelAppointment(appt) {
    const confirmed = await showConfirmModal(
      `Cancel appointment ${appt.reference || "#" + appt.id}?`,
      `Your appointment with ${appt.doctor_name} on ${fmtDate(appt.appointment_date)} at ${fmtTime(appt.appointment_time)} will be cancelled.`,
      "Cancel appointment",
      true
    );
    if (!confirmed) return;
    const statusNode = $("#patient-status");
    try {
      await api.post(`/patient/appointments/${appt.id}/cancel/`, {});
      showStatus(statusNode, `Appointment ${appt.reference || "#" + appt.id} was cancelled.`, false);
      await Promise.all([refreshDashboardSummary(), loadSection("appointments", currentPageMap.appointments)]);
    } catch (error) {
      showStatus(statusNode, `Could not cancel appointment: ${error.message}`, true);
    }
  }

  const SECTIONS = {
    appointments: {
      endpoint: "/patient/appointments/",
      cols: [
        ["Reference", r => r.reference || `#${r.id}`, true],
        ["Doctor", r => text(r.doctor_name)],
        ["Department", r => text(r.department_name)],
        ["Date", r => fmtDate(r.appointment_date)],
        ["Time", r => fmtTime(r.appointment_time)],
        ["Fee", r => (r.consultation_fee !== null && r.consultation_fee !== undefined ? money(r.consultation_fee) : "—")],
        ["Reason", r => text(r.reason)],
        ["Status", r => pill(r.status)],
        ["Remarks", r => text(r.admin_remarks)],
        ["Action", r => {
          const canCancel = (r.status === "Pending" || r.status === "Approved") && fmtDate(r.appointment_date) >= todayIso();
          if (!canCancel) return "—";
          return el("a", {
            href: "#",
            class: "act del",
            text: "Cancel",
            onclick: e => { e.preventDefault(); cancelAppointment(r); },
          });
        }],
      ],
    },
    bills: {
      endpoint: "/patient/bills/",
      cols: [
        ["Bill #", r => r.bill_number, true],
        ["Date", r => fmtDate(r.created_at)],
        ["Description", r => text(r.description)],
        ["Related", r => r.appointment_reference || r.admission_reference || "—"],
        ["Total", r => money(r.total_amount)],
        ["Paid", r => money(r.paid_amount)],
        ["Balance", r => money(r.balance)],
        ["Due Date", r => fmtDate(r.due_date)],
        ["Status", r => pill(r.status)],
        ["Details", r => el("a", {
          href: "#",
          class: "act",
          text: `${(r.items || []).length} item(s)`,
          onclick: e => { e.preventDefault(); showBillItemsModal(r); },
        })],
      ],
    },
    prescriptions: {
      endpoint: "/patient/prescriptions/",
      cols: [
        ["Prescription ID", r => r.reference || `#${r.id}`, true],
        ["Doctor", r => text(r.doctor_name)],
        ["Date", r => fmtDate(r.created_at)],
        ["Diagnosis", r => text(r.diagnosis)],
        ["Medicines & Instructions", r => {
          const items = r.items || [];
          if (!items.length) return "—";
          const list = el("div", { style: "white-space:normal;min-width:240px" });
          items.forEach(item => {
            const line = `${item.medicine_name} — ${item.dosage}, ${item.frequency}, ${item.duration_days} day(s), Qty ${item.quantity}` +
              (item.instructions ? ` (${item.instructions})` : "");
            list.append(el("div", { style: "margin-bottom:4px", text: line }));
          });
          return list;
        }],
        ["Doctor's Notes", r => text(r.notes)],
      ],
    },
  };

  async function loadSection(name, page = 1) {
    const cfg = SECTIONS[name];
    const section = document.getElementById(`section-${name}`);
    if (!cfg || !section) return;
    currentPageMap[name] = page;
    const status = $("[data-section-status]", section);
    const table = $("table", section);
    const empty = $("[data-empty]", section);
    const pager = $("[data-pager]", section);

    showStatus(status, `Loading ${name}…`);
    empty.hidden = true;
    table.replaceChildren();
    pager.replaceChildren();

    try {
      const params = new URLSearchParams({ page: String(page), page_size: "10" });
      if (name === "appointments" && apptStatusFilter) {
        params.set("status", apptStatusFilter);
      }
      const result = await api.get(`${cfg.endpoint}?${params}`);
      const rows = api.records(result);
      showStatus(status, "");

      if (!rows.length) {
        empty.hidden = false;
        return;
      }

      const thead = el("thead", {}, el("tr", {}, cfg.cols.map(([label]) => el("th", { text: label }))));
      const tbody = el("tbody", {}, rows.map(row =>
        el("tr", {}, cfg.cols.map(([, render, isId]) => {
          const content = render(row);
          const td = el("td", { class: isId ? "id" : "" });
          if (content && content.nodeType) td.append(content);
          else td.textContent = content;
          return td;
        }))
      ));
      table.replaceChildren(thead, tbody);

      const p = result.pagination || {};
      const cur = p.current_page || page;
      const tot = p.total_pages || 1;
      pager.replaceChildren(
        el("button", { class: "btn btn-light", type: "button", text: "Previous", disabled: !p.previous, onclick: () => loadSection(name, cur - 1) }),
        el("span", { style: "padding:8px", text: `Page ${cur} of ${tot} (${p.count ?? rows.length} total)` }),
        el("button", { class: "btn btn-light", type: "button", text: "Next", disabled: !p.next, onclick: () => loadSection(name, cur + 1) })
      );
    } catch (error) {
      showStatus(status, `Could not load ${name}: ${error.message}`, true);
    }
  }

  // ---- In-Portal Appointment Booking ----
  const deptSel = $("#pb-department");
  const docSel = $("#pb-doctor");
  const docInfo = $("#pb-doctor-info");
  const dateInput = $("#pb-date");
  const timeSel = $("#pb-time");
  const reasonInput = $("#pb-reason");
  const bookingFeedback = $("#patient-booking-feedback");
  const bookingForm = $("#patient-booking-form");
  const submitBtn = $("#pb-submit");
  const confirmModal = $("#patient-booking-modal");

  function showBookingMsg(msg, isError = true) {
    bookingFeedback.textContent = msg;
    bookingFeedback.style.display = msg ? "block" : "none";
    bookingFeedback.style.background = isError ? "#fff0f0" : "#e0f2e8";
    bookingFeedback.style.color = isError ? "#9b2525" : "#155724";
    bookingFeedback.setAttribute("role", isError ? "alert" : "status");
  }

  function updateDoctorInfo() {
    const doc = doctors.find(d => String(d.id) === docSel.value);
    if (!doc) {
      docInfo.textContent = "Choose a doctor to see fee and schedule.";
      return;
    }
    const parts = [];
    if (doc.specialization) parts.push(doc.specialization);
    if (doc.consultation_fee !== undefined && doc.consultation_fee !== null && Number(doc.consultation_fee) > 0) {
      parts.push(`Consultation fee: ${money(doc.consultation_fee)}`);
    } else {
      parts.push("Fee confirmed at desk");
    }
    if (doc.available_days) parts.push(`Days: ${doc.available_days}`);
    docInfo.textContent = parts.join(" • ");
  }

  function populateDoctors(chosenDept) {
    const prev = docSel.value;
    const filtered = chosenDept ? doctors.filter(d => String(d.department || "") === chosenDept) : doctors;
    docSel.replaceChildren(new Option("Choose a doctor...", ""));
    filtered.forEach(d => {
      const label = `${displayDoctor(d.full_name)}${d.department_name ? " — " + d.department_name : ""}`;
      docSel.append(new Option(label, String(d.id)));
    });
    if ([...docSel.options].some(o => o.value === prev)) {
      docSel.value = prev;
    }
    updateDoctorInfo();
  }

  async function refreshSlots() {
    const docId = docSel.value;
    const dateVal = dateInput.value;
    if (!docId || !dateVal) {
      timeSel.replaceChildren(new Option("Choose doctor & date first", ""));
      return;
    }
    if (dateVal < todayIso()) {
      timeSel.replaceChildren(new Option("Cannot book a past date", ""));
      showBookingMsg("Please choose today or a future date.", true);
      return;
    }
    timeSel.replaceChildren(new Option("Checking availability…", ""));
    try {
      const res = await api.get(
        `/public/appointments/slots/?doctor=${encodeURIComponent(docId)}&date=${encodeURIComponent(dateVal)}`,
        { skipAuth: true }
      );
      const data = (res && res.data) || {};
      const slots = data.slots || [];
      const freeCount = slots.filter(s => s.available).length;
      timeSel.replaceChildren();
      if (!freeCount) {
        const allUnavail = slots.length > 0 && slots.every(s => s.reason === "Unavailable");
        timeSel.append(new Option(
          allUnavail ? `Doctor unavailable on this day${data.available_days ? " (" + data.available_days + ")" : ""}` : "No slots available on this date",
          ""
        ));
        return;
      }
      timeSel.append(new Option("Choose an available time...", ""));
      slots.forEach(s => {
        const opt = new Option(s.available ? `${s.time} (Available)` : `${s.time} (${s.reason})`, s.time);
        opt.disabled = !s.available;
        timeSel.append(opt);
      });
    } catch (err) {
      timeSel.replaceChildren(new Option("Could not load slots", ""));
      showBookingMsg(err.message, true);
    }
  }

  async function ensureBookingCatalog() {
    dateInput.min = todayIso();
    if (!dateInput.value || dateInput.value < dateInput.min) {
      dateInput.value = dateInput.min;
    }
    if (!catalogLoaded) {
      try {
        const [deptRes, docRes] = await Promise.all([
          api.get("/public/departments/", { skipAuth: true }),
          api.get("/public/doctors/", { skipAuth: true }),
        ]);
        departments = api.records(deptRes);
        doctors = api.records(docRes);
        catalogLoaded = true;
        deptSel.replaceChildren(new Option("All departments", ""));
        departments.forEach(d => deptSel.append(new Option(d.name, String(d.id))));
        populateDoctors(deptSel.value);
      } catch (err) {
        showBookingMsg(`Could not load departments and doctors: ${err.message}`, true);
        return;
      }
    }
    await refreshSlots();
  }

  function resetBookingForm() {
    showBookingMsg("");
    deptSel.value = "";
    populateDoctors("");
    docSel.value = "";
    dateInput.min = todayIso();
    dateInput.value = todayIso();
    timeSel.replaceChildren(new Option("Choose doctor & date first", ""));
    reasonInput.value = "";
    updateDoctorInfo();
  }

  deptSel.addEventListener("change", () => {
    populateDoctors(deptSel.value);
    refreshSlots();
  });
  docSel.addEventListener("change", () => {
    const matchedDoc = doctors.find(d => String(d.id) === docSel.value);
    if (matchedDoc && matchedDoc.department && !deptSel.value) {
      deptSel.value = String(matchedDoc.department);
    }
    updateDoctorInfo();
    refreshSlots();
  });
  dateInput.addEventListener("change", refreshSlots);
  $("#btn-reset-booking").addEventListener("click", resetBookingForm);
  $("#btn-cancel-booking").addEventListener("click", () => switchTab("appointments", true));
  $("#btn-open-booking").addEventListener("click", () => switchTab("book-appointment", true));
  $("#btn-empty-book").addEventListener("click", () => switchTab("book-appointment", true));

  function openConfirmationModal(appt) {
    const feeLine = appt.consultation_fee ? ` • Fee: ${money(appt.consultation_fee)}` : "";
    $("#pb-modal-summary").textContent =
      `Your appointment with ${appt.doctor_name}${appt.department_name ? " (" + appt.department_name + ")" : ""} ` +
      `on ${fmtDate(appt.appointment_date)} at ${fmtTime(appt.appointment_time)}${feeLine} has been submitted with status ${appt.status}.`;
    $("#pb-modal-ref").textContent = `Appointment Reference: ${appt.reference || "#" + appt.id}`;
    confirmModal.style.display = "flex";
  }

  function closeConfirmationModal() {
    confirmModal.style.display = "none";
  }

  $("#pb-modal-bg").addEventListener("click", closeConfirmationModal);
  $("#pb-modal-another").addEventListener("click", () => {
    closeConfirmationModal();
    reasonInput.value = "";
    refreshSlots();
  });
  $("#pb-modal-back").addEventListener("click", () => {
    closeConfirmationModal();
    apptStatusFilter = "";
    $("#appt-status-filter").value = "";
    switchTab("appointments", true);
  });

  bookingForm.addEventListener("submit", async e => {
    e.preventDefault();
    if (isBooking) return;
    showBookingMsg("");

    const doctorId = docSel.value;
    const apptDate = dateInput.value;
    const apptTime = timeSel.value;
    if (!doctorId) {
      showBookingMsg("Please select a doctor.", true);
      docSel.focus();
      return;
    }
    if (!apptDate || apptDate < todayIso()) {
      showBookingMsg("Please select today or a future date.", true);
      dateInput.focus();
      return;
    }
    if (!apptTime) {
      showBookingMsg("Please select an available time slot.", true);
      timeSel.focus();
      return;
    }

    isBooking = true;
    submitBtn.disabled = true;
    submitBtn.textContent = "Booking…";
    try {
      const payload = {
        department: deptSel.value || "",
        doctor: Number(doctorId),
        appointment_date: apptDate,
        appointment_time: apptTime,
        reason: reasonInput.value.trim(),
      };
      const result = await api.post("/patient/appointments/", payload);
      const appt = (result && result.data) || result;
      await Promise.all([refreshDashboardSummary(), refreshSlots()]);
      openConfirmationModal(appt);
    } catch (err) {
      showBookingMsg(err.message || "Could not book appointment.", true);
    } finally {
      isBooking = false;
      submitBtn.disabled = false;
      submitBtn.textContent = "Confirm appointment";
    }
  });

  $("#appt-status-filter").addEventListener("change", e => {
    apptStatusFilter = e.target.value;
    loadSection("appointments", 1);
  });

  const VALID_TABS = ["appointments", "book-appointment", "bills", "prescriptions"];
  function switchTab(name, updateHash = false) {
    if (!VALID_TABS.includes(name)) name = "appointments";
    if (updateHash) history.replaceState(null, "", `#${name}`);
    document.querySelectorAll("#patient-tabs a[data-tab]").forEach(a => {
      a.classList.toggle("active", a.dataset.tab === name);
    });
    document.querySelectorAll("[data-panel]").forEach(panel => {
      panel.hidden = panel.dataset.panel !== name;
    });
    const menuToggle = document.getElementById("menu");
    if (menuToggle) menuToggle.checked = false;

    if (name === "book-appointment") {
      showStatus($("#patient-status"), "");
      ensureBookingCatalog();
    } else {
      loadSection(name, 1);
    }
  }

  document.querySelectorAll("#patient-tabs a[data-tab]").forEach(a => {
    a.addEventListener("click", e => {
      e.preventDefault();
      switchTab(a.dataset.tab, true);
    });
  });

  window.addEventListener("hashchange", () => {
    const tab = location.hash.replace("#", "") || "appointments";
    switchTab(tab, false);
  });

  $("#logout").addEventListener("click", async e => {
    e.preventDefault();
    try { await api.logout(); } catch (_) { api.clearSession(); }
    location.replace("../pages/login.html");
  });

  async function init() {
    const topStatus = $("#patient-status");
    try {
      const me = await api.currentUser();
      if (me.role !== "Patient") {
        location.replace(api.dashboardPathForRole(me.role, true));
        return;
      }
      await refreshDashboardSummary();
      const initialTab = location.hash.replace("#", "") || "appointments";
      switchTab(initialTab, false);
    } catch (error) {
      showStatus(topStatus, `Could not load patient portal: ${error.message}`, true);
    }
  }

  init();
}());
