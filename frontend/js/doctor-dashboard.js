(function () {
  const api = window.MediCareAPI;
  if (!api) return;
  if (!api.isLoggedIn()) {
    location.replace("../pages/login.html");
    return;
  }

  const $ = (selector, root = document) => root.querySelector(selector);
  const text = value => (value === null || value === undefined || value === "" ? "—" : String(value));
  const date = value => (value ? String(value).slice(0, 10) : "—");
  const time = value => (value ? String(value).slice(0, 5) : "—");
  const dateTime = value => (value ? String(value).replace("T", " ").slice(0, 16) : "—");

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

  const GOOD = ["Approved", "Completed", "Admitted"];
  const WARN = ["Pending"];
  const BAD = ["Rejected", "Cancelled", "Discharged"];
  function pill(val) {
    const cls = GOOD.includes(val) ? "c-green" : WARN.includes(val) ? "c-orange" : BAD.includes(val) ? "c-red" : "c-blue";
    return el("span", { class: `pill ${cls}`, text: text(val) });
  }

  function showFeedback(message, isError = false) {
    const box = $("#dashboard-status");
    if (!box) return;
    box.textContent = message;
    box.setAttribute("role", isError ? "alert" : "status");
    box.style.cssText = message
      ? `padding:12px 16px;margin:0 0 16px;border-radius:8px;background:${isError ? "#fff0f0" : "#edf6ff"};color:${isError ? "#9b2525" : "#173d73"}`
      : "";
  }

  function openModal(color, title, body, wide = false) {
    const box = el("div", { class: "modal-box" });
    if (wide) box.style.width = "700px";
    const root = el("div", { class: `modal ${color || ""}`, style: "display:flex" },
      el("div", { class: "modal-bg", onclick: () => root.remove() }),
      box
    );
    box.append(el("h2", { text: title }), body);
    document.body.append(root);
    return { root, close: () => root.remove() };
  }

  function showRemarksModal(title, okLabel, danger, onSubmit) {
    const input = el("textarea", { rows: 2, placeholder: "Optional clinical / scheduling notes..." });
    const err = el("p", { role: "alert", style: "display:none;color:#9b2525;margin-bottom:10px" });
    const btn = el("button", { class: `btn${danger ? " btn-danger" : ""}`, type: "submit", text: okLabel });
    const form = el("form", {},
      err,
      el("label", { class: "field" }, "Remarks (optional)", input),
      el("div", { class: "modal-actions" },
        el("button", { class: "btn btn-light", type: "button", text: "Cancel", onclick: () => m.close() }),
        btn
      )
    );
    const m = openModal("c-blue", title, form);
    form.addEventListener("submit", async e => {
      e.preventDefault();
      btn.disabled = true;
      err.style.display = "none";
      try {
        await onSubmit(input.value.trim());
        m.close();
      } catch (error) {
        err.textContent = error.message;
        err.style.display = "block";
      } finally {
        btn.disabled = false;
      }
    });
  }

  function showEditPatientModal(patient) {
    const allergies = el("textarea", { rows: 2 });
    allergies.value = patient.allergies || "";
    const history = el("textarea", { rows: 4 });
    history.value = patient.medical_history || "";
    const err = el("p", { role: "alert", style: "display:none;color:#9b2525;margin-bottom:10px" });
    const save = el("button", { class: "btn", type: "submit", text: "Save clinical notes" });
    const form = el("form", {},
      err,
      el("p", { style: "color:#6b7589;margin-bottom:12px", text: `${patient.code} — ${patient.full_name}` }),
      el("label", { class: "field" }, "Allergies", allergies),
      el("label", { class: "field" }, "Medical history", history),
      el("div", { class: "modal-actions" },
        el("button", { class: "btn btn-light", type: "button", text: "Cancel", onclick: () => m.close() }),
        save
      )
    );
    const m = openModal("c-teal", "Update patient clinical info", form);
    form.addEventListener("submit", async e => {
      e.preventDefault();
      save.disabled = true;
      err.style.display = "none";
      try {
        await api.patch(`/doctor/patients/${patient.id}/`, {
          allergies: allergies.value.trim(),
          medical_history: history.value.trim(),
        });
        m.close();
        showFeedback(`Updated clinical record for ${patient.full_name}.`);
        loadCollection(configsMap.patients, currentPages.patients);
      } catch (error) {
        err.textContent = error.message;
        err.style.display = "block";
      } finally {
        save.disabled = false;
      }
    });
  }

  function showEditAdmissionModal(admission) {
    const diag = el("textarea", { rows: 2 });
    diag.value = admission.diagnosis || "";
    const notes = el("textarea", { rows: 3 });
    notes.value = admission.notes || "";
    const err = el("p", { role: "alert", style: "display:none;color:#9b2525;margin-bottom:10px" });
    const save = el("button", { class: "btn", type: "submit", text: "Save admission notes" });
    const form = el("form", {},
      err,
      el("p", { style: "color:#6b7589;margin-bottom:12px", text: `${admission.patient_name} — Room ${admission.room_number}` }),
      el("label", { class: "field" }, "Diagnosis", diag),
      el("label", { class: "field" }, "Clinical notes", notes),
      el("div", { class: "modal-actions" },
        el("button", { class: "btn btn-light", type: "button", text: "Cancel", onclick: () => m.close() }),
        save
      )
    );
    const m = openModal("c-blue", "Update admission details", form);
    form.addEventListener("submit", async e => {
      e.preventDefault();
      save.disabled = true;
      err.style.display = "none";
      try {
        await api.patch(`/doctor/admissions/${admission.id}/`, {
          diagnosis: diag.value.trim(),
          notes: notes.value.trim(),
        });
        m.close();
        showFeedback(`Updated admission for ${admission.patient_name}.`);
        loadCollection(configsMap.admissions, currentPages.admissions);
      } catch (error) {
        err.textContent = error.message;
        err.style.display = "block";
      } finally {
        save.disabled = false;
      }
    });
  }

  async function fetchAllDoctorPages(endpoint) {
    let url = `/doctor/${endpoint}/?page_size=100`;
    const rows = [];
    while (url) {
      const res = await api.get(url);
      rows.push(...api.records(res));
      const next = res && res.pagination && res.pagination.next;
      if (next) {
        const parsed = new URL(next, window.location.origin);
        url = parsed.pathname.replace(/^\/api/, "") + parsed.search;
      } else {
        url = null;
      }
    }
    return rows;
  }

  async function showPrescriptionModal(existing = null) {
    const err = el("p", { role: "alert", style: "display:none;color:#9b2525;margin-bottom:10px" });
    const body = el("div", {}, el("p", { text: "Loading patients and medicines…" }));
    const m = openModal("c-teal", existing ? `Edit Prescription #${existing.id}` : "New Prescription", body, true);

    try {
      const [patients, appointments, medicines] = await Promise.all([
        fetchAllDoctorPages("patients"),
        fetchAllDoctorPages("appointments"),
        fetchAllDoctorPages("medicines"),
      ]);
      if (!patients.length) {
        body.replaceChildren(
          el("p", { text: "No patients are currently assigned to you." }),
          el("div", { class: "modal-actions" },
            el("button", { class: "btn btn-light", type: "button", text: "Close", onclick: () => m.close() })
          )
        );
        return;
      }

      const patientSel = el("select", { required: true },
        el("option", { value: "", text: "Choose patient..." }),
        ...patients.map(p => el("option", { value: String(p.id), text: `${p.code} — ${p.full_name}` }))
      );
      if (existing) patientSel.value = String(existing.patient);

      const apptSel = el("select", {});
      function populateAppts() {
        const pid = patientSel.value;
        const filtered = appointments.filter(a => !pid || String(a.patient) === String(pid));
        apptSel.replaceChildren(
          el("option", { value: "", text: "— None (optional) —" }),
          ...filtered.map(a => el("option", {
            value: String(a.id),
            text: `#${a.id} — ${a.patient_name} (${a.appointment_date} ${time(a.appointment_time)})`,
          }))
        );
        if (existing && existing.appointment) apptSel.value = String(existing.appointment);
      }
      patientSel.addEventListener("change", populateAppts);
      populateAppts();

      const diagnosis = el("textarea", { rows: 2 });
      diagnosis.value = existing ? (existing.diagnosis || "") : "";
      const notes = el("textarea", { rows: 2 });
      notes.value = existing ? (existing.notes || "") : "";

      const linesWrap = el("div", { style: "grid-column:1 / -1" });
      const rows = [];
      function addMedicineRow(item = {}) {
        const medSel = el("select", { required: true },
          el("option", { value: "", text: "Choose medicine..." }),
          ...medicines.map(med => el("option", { value: String(med.id), text: `${med.name} (${med.quantity} in stock)` }))
        );
        if (item.medicine) medSel.value = String(item.medicine);
        const dosage = el("input", { type: "text", required: true, placeholder: "e.g. 500mg", value: item.dosage || "" });
        const frequency = el("input", { type: "text", required: true, placeholder: "e.g. 3 times a day", value: item.frequency || "" });
        const duration = el("input", { type: "number", min: 1, required: true, value: item.duration_days || 5 });
        const quantity = el("input", { type: "number", min: 1, required: true, value: item.quantity || 10 });
        const instructions = el("input", { type: "text", placeholder: "After meals", value: item.instructions || "" });

        const entry = { medSel, dosage, frequency, duration, quantity, instructions };
        const rowBox = el("div", { style: "border:1px solid #dfe5ee;border-radius:10px;padding:10px;margin-bottom:10px;display:grid;grid-template-columns:repeat(2,1fr);gap:0 12px" },
          el("label", { class: "field" }, "Medicine", medSel),
          el("label", { class: "field" }, "Dosage", dosage),
          el("label", { class: "field" }, "Frequency", frequency),
          el("label", { class: "field" }, "Days", duration),
          el("label", { class: "field" }, "Quantity", quantity),
          el("label", { class: "field" }, "Instructions", instructions),
          el("a", {
            href: "#",
            class: "act del",
            text: "Remove",
            onclick: e => {
              e.preventDefault();
              if (rows.length > 1) {
                rows.splice(rows.indexOf(entry), 1);
                rowBox.remove();
              }
            },
          })
        );
        rows.push(entry);
        linesWrap.append(rowBox);
      }

      const initialItems = existing && existing.items && existing.items.length ? existing.items : [{}];
      initialItems.forEach(addMedicineRow);

      const save = el("button", { class: "btn", type: "submit", text: "Save prescription" });
      const form = el("form", {},
        err,
        el("div", { style: "display:grid;grid-template-columns:repeat(2,1fr);gap:0 16px" },
          el("label", { class: "field" }, "Patient", patientSel),
          el("label", { class: "field" }, "Appointment (optional)", apptSel),
          el("label", { class: "field", style: "grid-column:1 / -1" }, "Diagnosis", diagnosis),
          el("label", { class: "field", style: "grid-column:1 / -1" }, "Notes", notes),
          el("div", { style: "grid-column:1 / -1;margin-bottom:8px" },
            el("strong", { style: "font-size:12px;text-transform:uppercase;color:#6b7589", text: "Medicines" })
          ),
          linesWrap,
          el("div", { style: "grid-column:1 / -1;margin-bottom:12px" },
            el("a", { href: "#", class: "act", text: "+ Add medicine", onclick: e => { e.preventDefault(); addMedicineRow(); } })
          )
        ),
        el("div", { class: "modal-actions" },
          el("button", { class: "btn btn-light", type: "button", text: "Cancel", onclick: () => m.close() }),
          save
        )
      );
      body.replaceChildren(form);

      form.addEventListener("submit", async e => {
        e.preventDefault();
        save.disabled = true;
        err.style.display = "none";
        const payload = {
          patient: Number(patientSel.value),
          appointment: apptSel.value ? Number(apptSel.value) : null,
          diagnosis: diagnosis.value.trim(),
          notes: notes.value.trim(),
          items: rows.map(r => ({
            medicine: Number(r.medSel.value),
            dosage: r.dosage.value.trim(),
            frequency: r.frequency.value.trim(),
            duration_days: Number(r.duration.value),
            quantity: Number(r.quantity.value),
            instructions: r.instructions.value.trim(),
          })),
        };
        try {
          if (existing) {
            await api.patch(`/doctor/prescriptions/${existing.id}/`, payload);
            showFeedback(`Prescription #${existing.id} updated.`);
          } else {
            await api.post("/doctor/prescriptions/", payload);
            showFeedback("Prescription created successfully.");
          }
          m.close();
          await Promise.all([loadDashboard(), loadCollection(configsMap.prescriptions, 1)]);
        } catch (error) {
          err.textContent = error.message;
          err.style.display = "block";
        } finally {
          save.disabled = false;
        }
      });
    } catch (error) {
      body.replaceChildren(
        el("p", { role: "alert", style: "color:#9b2525", text: error.message }),
        el("div", { class: "modal-actions" },
          el("button", { class: "btn btn-light", type: "button", text: "Close", onclick: () => m.close() })
        )
      );
    }
  }

  async function appointmentAction(row, action, label, danger = false) {
    showRemarksModal(`${label} appointment for ${row.patient_name}?`, label, danger, async remarks => {
      if (action === "complete") {
        await api.post(`/doctor/appointments/${row.id}/status/`, { status: "Completed", remarks });
      } else {
        await api.post(`/doctor/appointments/${row.id}/${action}/`, { remarks });
      }
      showFeedback(`Appointment #${row.id} updated.`);
      await Promise.all([loadDashboard(), loadCollection(configsMap.appointments, currentPages.appointments)]);
    });
  }

  const currentPages = { appointments: 1, patients: 1, admissions: 1, prescriptions: 1 };
  let apptStatusFilter = "";
  let patientSearchQuery = "";

  const configs = [
    {
      id: "appointments",
      endpoint: "appointments",
      title: "appointments",
      columns: [
        ["Patient", row => row.patient_name],
        ["Date", row => date(row.appointment_date)],
        ["Time", row => time(row.appointment_time)],
        ["Status", row => pill(row.status)],
        ["Reason", row => row.reason],
        ["Notes", row => row.admin_remarks],
        ["Actions", row => {
          const wrap = el("span");
          if (row.status === "Pending") {
            wrap.append(
              el("a", { href: "#", class: "act", text: "Approve", onclick: e => { e.preventDefault(); appointmentAction(row, "approve", "Approve"); } }),
              el("a", { href: "#", class: "act del", text: "Reject", onclick: e => { e.preventDefault(); appointmentAction(row, "reject", "Reject", true); } }),
              el("a", { href: "#", class: "act del", text: "Cancel", onclick: e => { e.preventDefault(); appointmentAction(row, "cancel", "Cancel", true); } })
            );
          } else if (row.status === "Approved") {
            wrap.append(
              el("a", { href: "#", class: "act", text: "Complete", onclick: e => { e.preventDefault(); appointmentAction(row, "complete", "Complete"); } }),
              el("a", { href: "#", class: "act del", text: "Cancel", onclick: e => { e.preventDefault(); appointmentAction(row, "cancel", "Cancel", true); } })
            );
          } else {
            wrap.textContent = "—";
          }
          return wrap;
        }],
      ],
    },
    {
      id: "patients",
      endpoint: "patients",
      title: "patients",
      columns: [
        ["Patient ID", row => row.code],
        ["Name", row => row.full_name],
        ["Age", row => row.age],
        ["Phone", row => row.phone],
        ["Blood group", row => row.blood_group],
        ["Allergies", row => row.allergies],
        ["Medical history", row => row.medical_history],
        ["Actions", row => el("a", {
          href: "#",
          class: "act",
          text: "Edit clinical notes",
          onclick: e => { e.preventDefault(); showEditPatientModal(row); },
        })],
      ],
    },
    {
      id: "admissions",
      endpoint: "admissions",
      title: "admissions",
      columns: [
        ["Patient", row => row.patient_name],
        ["Room", row => row.room_number],
        ["Admitted", row => dateTime(row.admission_date)],
        ["Discharged", row => dateTime(row.discharge_date)],
        ["Status", row => pill(row.status)],
        ["Diagnosis", row => row.diagnosis],
        ["Notes", row => row.notes],
        ["Actions", row => {
          const wrap = el("span", {},
            el("a", { href: "#", class: "act", text: "Update notes", onclick: e => { e.preventDefault(); showEditAdmissionModal(row); } })
          );
          if (row.status === "Admitted") {
            wrap.append(el("a", {
              href: "#",
              class: "act del",
              text: "Discharge",
              onclick: e => {
                e.preventDefault();
                showRemarksModal(`Discharge ${row.patient_name} from Room ${row.room_number}?`, "Discharge", true, async notes => {
                  await api.post(`/doctor/admissions/${row.id}/discharge/`, notes ? { notes } : {});
                  showFeedback(`${row.patient_name} discharged.`);
                  await Promise.all([loadDashboard(), loadCollection(configsMap.admissions, currentPages.admissions)]);
                });
              },
            }));
          }
          return wrap;
        }],
      ],
    },
    {
      id: "prescriptions",
      endpoint: "prescriptions",
      title: "prescriptions",
      columns: [
        ["Patient", row => row.patient_name],
        ["Diagnosis", row => row.diagnosis],
        ["Medicines", row => (row.items || []).map(item =>
          `${item.medicine_name}: ${item.dosage}, ${item.frequency} for ${item.duration_days} day(s)`
        ).join("; ")],
        ["Notes", row => row.notes],
        ["Date", row => dateTime(row.created_at)],
        ["Actions", row => el("a", {
          href: "#",
          class: "act",
          text: "Edit",
          onclick: e => { e.preventDefault(); showPrescriptionModal(row); },
        })],
      ],
    },
  ];
  const configsMap = Object.fromEntries(configs.map(c => [c.id, c]));

  function renderProfile(doctor) {
    const name = doctor.full_name ? `Dr. ${doctor.full_name}` : "Doctor";
    $("#doctor-name").textContent = name;
    $("#avatar").textContent = (doctor.full_name || "DR").split(/\s+/).slice(0, 2).map(part => part[0]).join("").toUpperCase();
    $("#specialization").textContent = doctor.specialization || "Doctor";
    $("#doctor-department").textContent = doctor.department_name || "Department not assigned";

    const details = [
      ["Email", doctor.email],
      ["Phone", doctor.phone],
      ["Department", doctor.department_name],
      ["Specialization", doctor.specialization],
      ["Qualification", doctor.qualification],
      ["Experience", doctor.experience_years === undefined ? "" : `${doctor.experience_years} years`],
      ["Available days", doctor.available_days],
      ["Consultation fee", doctor.consultation_fee === undefined ? "" : `Rs ${doctor.consultation_fee}`],
    ];
    const profile = $("#doctor-profile");
    profile.replaceChildren();
    details.forEach(([label, value]) => {
      const row = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = `${label}: `;
      row.append(strong, document.createTextNode(text(value)));
      profile.append(row);
    });
  }

  function renderSummary(summary) {
    const metrics = [
      ["Appointments", summary.total_appointments, "c-blue"],
      ["Upcoming", summary.upcoming_appointments, "c-teal"],
      ["Today", summary.todays_appointments, "c-green"],
      ["Pending", summary.pending_appointments, "c-orange"],
      ["My patients", summary.total_patients, "c-purple"],
      ["Active admissions", summary.active_admissions, "c-blue"],
      ["Prescriptions", summary.total_prescriptions, "c-teal"],
    ];
    const cards = $("#summary");
    cards.replaceChildren();
    metrics.forEach(([label, count, color]) => {
      const card = document.createElement("div");
      card.className = `card metric ${color}`;
      const title = document.createElement("span");
      title.textContent = label;
      const value = document.createElement("strong");
      value.textContent = text(count);
      card.append(title, value);
      cards.append(card);
    });
  }

  async function loadDashboard() {
    try {
      const result = await api.get("/doctor/dashboard/");
      const data = result.data || result;
      renderProfile(data.doctor);
      renderSummary(data.summary);
    } catch (error) {
      showFeedback(`Could not load your doctor dashboard: ${error.message}`, true);
    }
  }

  async function loadCollection(config, page) {
    currentPages[config.id] = page;
    const section = document.getElementById(config.id);
    const status = $("[data-section-status]", section);
    const table = $("table", section);
    const pager = $("[data-pager]", section);
    status.textContent = `Loading ${config.title}…`;
    table.replaceChildren();
    pager.replaceChildren();

    try {
      const params = new URLSearchParams({ page: String(page), page_size: "20" });
      if (config.id === "appointments" && apptStatusFilter) {
        params.set("status", apptStatusFilter);
      }
      if (config.id === "patients" && patientSearchQuery) {
        params.set("search", patientSearchQuery);
      }
      const result = await api.get(`/doctor/${config.endpoint}/?${params}`);
      const rows = api.records(result);
      const body = document.createElement("tbody");
      if (!rows.length) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");
        cell.colSpan = config.columns.length;
        cell.textContent = `No ${config.title} found.`;
        row.append(cell);
        body.append(row);
      } else {
        rows.forEach(record => {
          const row = document.createElement("tr");
          config.columns.forEach(([, getValue]) => {
            const cell = document.createElement("td");
            const val = getValue(record);
            if (val && val.nodeType) cell.append(val);
            else cell.textContent = text(val);
            row.append(cell);
          });
          body.append(row);
        });
      }

      const head = document.createElement("thead");
      const heading = document.createElement("tr");
      config.columns.forEach(([label]) => {
        const cell = document.createElement("th");
        cell.textContent = label;
        heading.append(cell);
      });
      head.append(heading);
      table.replaceChildren(head, body);
      status.textContent = "";

      const pagination = result.pagination || {};
      const cur = pagination.current_page || page;
      const tot = pagination.total_pages || 1;
      pager.replaceChildren(
        el("button", { class: "btn btn-light", type: "button", text: "Previous", disabled: !pagination.previous, onclick: () => loadCollection(config, cur - 1) }),
        el("span", { style: "padding:8px", text: `Page ${cur} of ${tot} (${pagination.count || rows.length} total)` }),
        el("button", { class: "btn btn-light", type: "button", text: "Next", disabled: !pagination.next, onclick: () => loadCollection(config, cur + 1) })
      );
    } catch (error) {
      status.textContent = `Could not load ${config.title}: ${error.message}`;
      status.setAttribute("role", "alert");
    }
  }

  $("#btn-new-prescription").addEventListener("click", () => showPrescriptionModal(null));

  const apptFilterEl = $("#doc-appt-status-filter");
  if (apptFilterEl) {
    apptFilterEl.addEventListener("change", () => {
      apptStatusFilter = apptFilterEl.value;
      loadCollection(configsMap.appointments, 1);
    });
  }

  const patSearchEl = $("#doc-patient-search");
  if (patSearchEl) {
    let timer;
    patSearchEl.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        patientSearchQuery = patSearchEl.value.trim();
        loadCollection(configsMap.patients, 1);
      }, 300);
    });
  }

  document.querySelectorAll(".sidebar nav a").forEach(link => {
    link.addEventListener("click", () => {
      document.querySelectorAll(".sidebar nav a").forEach(a => a.classList.remove("active"));
      link.classList.add("active");
      const menuToggle = document.getElementById("menu");
      if (menuToggle) menuToggle.checked = false;
    });
  });

  $("#logout").addEventListener("click", async event => {
    event.preventDefault();
    try { await api.logout(); } catch (_) { api.clearSession(); }
    location.replace("../pages/login.html");
  });

  async function init() {
    try {
      const me = await api.currentUser();
      if (me.role !== "Doctor") {
        location.replace(api.dashboardPathForRole(me.role, true));
        return;
      }
      loadDashboard();
      configs.forEach(config => loadCollection(config, 1));
    } catch (error) {
      showFeedback(`Could not verify doctor session: ${error.message}`, true);
    }
  }

  init();
}());
