(async function () {
  const api = window.MediCareAPI;
  if (!api) return;

  const isInPages = /\/pages\//.test(location.pathname);
  const prefix = isInPages ? "../" : "";
  const pagesPrefix = isInPages ? "" : "pages/";

  const normalize = v => String(v || "").trim().toLowerCase();
  const slugify = v => normalize(v).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const displayDoctor = name => (/^dr\.?\s/i.test(name) ? name : `Dr. ${name}`);
  const todayIso = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  };

  const deptImages = {
    cardiology: "cardiology.jpeg",
    emergency: "emergency.jpeg",
    "general medicine": "medicine.jpeg",
    medicine: "medicine.jpeg",
    neurology: "neurology.jpeg",
    pediatrics: "pediatriction.jpeg",
    pediatric: "pediatriction.jpeg",
    orthopedics: "orthopedics.jpeg",
  };
  const deptColors = ["c-blue", "c-teal", "c-orange", "c-purple"];

  let departments = [];
  let doctors = [];
  try {
    const [deptRes, docRes] = await Promise.all([
      api.get("/public/departments/", { skipAuth: true }),
      api.get("/public/doctors/", { skipAuth: true }),
    ]);
    departments = api.records(deptRes);
    doctors = api.records(docRes);
  } catch (err) {
    console.error("Failed to load public catalog:", err);
  }
  const statsBox = document.getElementById("public-stats");
  if (statsBox) {
    try {
      const sumRes = await api.get("/public/summary/", { skipAuth: true });
      const s = (sumRes && sumRes.data) || {};
      const setStat = (k, v) => {
        const node = statsBox.querySelector(`[data-stat="${k}"]`);
        if (node && v !== undefined) node.textContent = String(v);
      };
      setStat("doctors", s.doctors_count);
      setStat("rooms", s.rooms_count);
      setStat("departments", s.departments_count);
    } catch (_) {}
  }
  function renderDepartmentsGrid(grid, maxItems = null) {
    if (!grid) return;
    if (!departments.length) {
      grid.replaceChildren(Object.assign(document.createElement("p"), { textContent: "No active departments available right now." }));
      return;
    }
    const items = maxItems ? departments.slice(0, maxItems) : departments;
    grid.replaceChildren(...items.map((dept, idx) => {
      const card = document.createElement("article");
      card.className = `card dept ${deptColors[idx % deptColors.length]}`;

      const img = document.createElement("img");
      img.src = `${prefix}images/${deptImages[normalize(dept.name)] || "medicine.jpeg"}`;
      img.alt = "";

      const h3 = document.createElement("h3");
      h3.textContent = dept.name;

      const p = document.createElement("p");
      p.textContent = dept.description || `Specialist care in ${dept.name}.`;

      const meta = document.createElement("p");
      const metaBits = [];
      if (dept.location) metaBits.push(dept.location);
      if (dept.doctors_count !== undefined) metaBits.push(`${dept.doctors_count} doctor(s)`);
      meta.textContent = metaBits.join(" • ");

      const link = document.createElement("a");
      link.href = `${pagesPrefix}our-doctors.html#${slugify(dept.name)}`;
      link.textContent = "View doctors ›";

      card.append(img, h3, p);
      if (metaBits.length) card.append(meta);
      card.append(link);
      return card;
    }));
  }

  renderDepartmentsGrid(document.getElementById("homepage-departments-grid"), 4);
  renderDepartmentsGrid(document.getElementById("departments-page-grid"));
  const deptStatus = document.getElementById("departments-status");
  if (deptStatus && !departments.length) {
    deptStatus.textContent = "Departments are currently unavailable.";
  }
  const homeDocsGrid = document.getElementById("homepage-doctors-grid");
  const homeDocSearch = document.getElementById("homepage-doctor-search");
  if (homeDocsGrid) {
    const renderHomeDoctors = (query = "") => {
      const q = normalize(query);
      const filtered = doctors.filter(d => {
        if (!q) return true;
        return (
          normalize(d.full_name).includes(q) ||
          normalize(d.specialization).includes(q) ||
          normalize(d.department_name).includes(q)
        );
      }).slice(0, 8);

      if (!filtered.length) {
        homeDocsGrid.replaceChildren(Object.assign(document.createElement("p"), {
          textContent: doctors.length ? "No matching doctors found." : "No active doctors available right now.",
        }));
        return;
      }

      homeDocsGrid.replaceChildren(...filtered.map(d => {
        const card = document.createElement("article");
        card.className = "card";
        const img = document.createElement("img");
        img.src = "images/doctor.svg";
        img.alt = "";
        const h3 = document.createElement("h3");
        h3.textContent = displayDoctor(d.full_name);
        const spec = document.createElement("p");
        spec.textContent = [d.specialization, d.department_name].filter(Boolean).join(" — ");
        const qual = document.createElement("p");
        qual.textContent = d.qualification || (d.available_days ? `Days: ${d.available_days}` : "");
        const btn = document.createElement("a");
        btn.className = "btn";
        btn.href = `pages/book-appointment.html?doctor=${encodeURIComponent(d.id)}${d.department ? "&department=" + encodeURIComponent(d.department) : ""}`;
        btn.textContent = "Book appointment";
        card.append(img, h3, spec);
        if (qual.textContent) card.append(qual);
        card.append(btn);
        return card;
      }));
    };
    renderHomeDoctors();
    if (homeDocSearch) {
      homeDocSearch.addEventListener("input", () => renderHomeDoctors(homeDocSearch.value));
    }
  }
  const homeDeptSel = document.getElementById("homepage-department");
  const homeDocSel = document.getElementById("homepage-doctor");
  const homeDate = document.getElementById("homepage-date");
  if (homeDate) {
    homeDate.min = todayIso();
    homeDate.value = todayIso();
  }
  if (homeDeptSel && homeDocSel) {
    homeDeptSel.replaceChildren(new Option("All departments", ""));
    departments.forEach(d => homeDeptSel.append(new Option(d.name, String(d.id))));

    const populateHomeDocs = () => {
      const chosenDept = homeDeptSel.value;
      const filtered = chosenDept ? doctors.filter(d => String(d.department || "") === chosenDept) : doctors;
      homeDocSel.replaceChildren(new Option("Any doctor", ""));
      filtered.forEach(d => {
        const label = `${displayDoctor(d.full_name)}${d.department_name ? " — " + d.department_name : ""}`;
        homeDocSel.append(new Option(label, String(d.id)));
      });
    };
    homeDeptSel.addEventListener("change", populateHomeDocs);
    populateHomeDocs();
  }
  const doctorList = document.getElementById("doctor-list");
  const filtersBar = document.getElementById("doctor-filters");
  if (doctorList && filtersBar) {
    const status = document.getElementById("doctors-status");
    if (!doctors.length) {
      if (status) status.textContent = "No active doctors available right now.";
    } else {
      if (status) status.textContent = "";
      const deptMap = new Map();
      departments.forEach(d => deptMap.set(slugify(d.name), d.name));
      doctors.forEach(d => {
        if (d.department_name) deptMap.set(slugify(d.department_name), d.department_name);
      });

      const allLink = document.createElement("a");
      allLink.href = "#all";
      allLink.textContent = "All";
      filtersBar.replaceChildren(allLink);
      deptMap.forEach((name, slug) => {
        const link = document.createElement("a");
        link.href = `#${slug}`;
        link.textContent = name;
        filtersBar.append(link);
      });

      doctorList.replaceChildren(...doctors.map(d => {
        const slug = slugify(d.department_name || "other");
        const card = document.createElement("article");
        card.className = "card";
        card.dataset.deptSlug = slug;

        const img = document.createElement("img");
        img.src = "../images/doctor.svg";
        img.alt = "";

        const h3 = document.createElement("h3");
        h3.textContent = displayDoctor(d.full_name);

        const spec = document.createElement("p");
        spec.textContent = [d.specialization, d.department_name].filter(Boolean).join(" — ");

        const extra = document.createElement("p");
        extra.textContent = d.available_days ? `Days: ${d.available_days}` : "";

        const btn = document.createElement("a");
        btn.className = "btn";
        btn.href = `book-appointment.html?doctor=${encodeURIComponent(d.id)}${d.department ? "&department=" + encodeURIComponent(d.department) : ""}`;
        btn.textContent = "Book now";

        card.append(img, h3, spec);
        if (d.available_days) card.append(extra);
        card.append(btn);
        return card;
      }));

      const applyFilter = () => {
        const slug = decodeURIComponent(location.hash.slice(1) || "all");
        doctorList.querySelectorAll("article").forEach(card => {
          card.hidden = slug !== "all" && slug !== "" && card.dataset.deptSlug !== slug;
        });
      };
      window.addEventListener("hashchange", applyFilter);
      applyFilter();
    }
  }
  const bookingForm = document.getElementById("public-booking-form");
  if (!bookingForm) return;

  const deptSel = document.getElementById("appointment-department");
  const docSel = document.getElementById("appointment-doctor");
  const dateInput = document.getElementById("appointment-date");
  const timeSel = document.getElementById("appointment-time");
  const guestBox = document.getElementById("guest-patient-fields");
  const authBanner = document.getElementById("booking-auth-banner");
  const feedback = document.getElementById("booking-feedback");

  let loggedInPatient = null;
  if (api.isLoggedIn()) {
    try {
      const me = await api.currentUser({ noRedirect: true });
      if (me && me.role === "Patient" && me.patient) {
        loggedInPatient = me.patient;
        guestBox.hidden = true;
        guestBox.querySelectorAll("input, select").forEach(inp => { inp.required = false; });
        authBanner.hidden = false;
        authBanner.textContent = `Booking as signed-in patient: ${loggedInPatient.full_name} (${loggedInPatient.code})`;
      }
    } catch (_) {}
  }
  if (!loggedInPatient) {
    guestBox.querySelector('input[name="patient_name"]').required = true;
    guestBox.querySelector('input[name="phone"]').required = true;
    guestBox.querySelector('select[name="gender"]').required = true;
  }

  function showBookingMsg(msg, isError = true) {
    feedback.textContent = msg;
    feedback.style.display = msg ? "block" : "none";
    feedback.style.background = isError ? "#fff0f0" : "#e0f2e8";
    feedback.style.color = isError ? "#9b2525" : "#155724";
  }

  deptSel.replaceChildren(new Option("All departments", ""));
  departments.forEach(d => deptSel.append(new Option(d.name, String(d.id))));

  function populateDoctorsSelect(chosenDept) {
    const filtered = chosenDept ? doctors.filter(d => String(d.department || "") === chosenDept) : doctors;
    const prev = docSel.value;
    docSel.replaceChildren(new Option("Choose a doctor...", ""));
    filtered.forEach(d => {
      const label = `${displayDoctor(d.full_name)}${d.department_name ? " — " + d.department_name : ""}`;
      docSel.append(new Option(label, String(d.id)));
    });
    if ([...docSel.options].some(o => o.value === prev)) {
      docSel.value = prev;
    }
  }

  async function refreshSlots() {
    const docId = docSel.value;
    const dateVal = dateInput.value;
    if (!docId || !dateVal) {
      timeSel.replaceChildren(new Option("Choose doctor & date first", ""));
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
      timeSel.replaceChildren();
      const freeCount = slots.filter(s => s.available).length;
      if (!freeCount) {
        timeSel.append(new Option("No slots available on this date", ""));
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

  dateInput.min = todayIso();
  const params = new URLSearchParams(location.search);
  const qDept = params.get("department") || "";
  const qDoc = params.get("doctor") || "";
  const qDate = params.get("date") || todayIso();

  if (qDept && [...deptSel.options].some(o => o.value === qDept)) {
    deptSel.value = qDept;
  }
  populateDoctorsSelect(deptSel.value);

  if (qDoc && [...docSel.options].some(o => o.value === qDoc)) {
    docSel.value = qDoc;
    const matchedDoc = doctors.find(d => String(d.id) === qDoc);
    if (matchedDoc && matchedDoc.department && !deptSel.value) {
      deptSel.value = String(matchedDoc.department);
    }
  }
  dateInput.value = qDate >= dateInput.min ? qDate : dateInput.min;

  deptSel.addEventListener("change", () => {
    populateDoctorsSelect(deptSel.value);
    refreshSlots();
  });
  docSel.addEventListener("change", () => {
    const matchedDoc = doctors.find(d => String(d.id) === docSel.value);
    if (matchedDoc && matchedDoc.department && !deptSel.value) {
      deptSel.value = String(matchedDoc.department);
    }
    refreshSlots();
  });
  dateInput.addEventListener("change", refreshSlots);
  refreshSlots();

  bookingForm.addEventListener("submit", async event => {
    event.preventDefault();
    showBookingMsg("");

    const doctorId = docSel.value;
    const apptDate = dateInput.value;
    const apptTime = timeSel.value;
    if (!doctorId || !apptDate || !apptTime) {
      showBookingMsg("Please choose a doctor, date, and available time slot.", true);
      return;
    }

    const body = {
      doctor: Number(doctorId),
      department: deptSel.value || "",
      appointment_date: apptDate,
      appointment_time: apptTime,
      reason: bookingForm.elements.reason.value.trim(),
    };
    if (!loggedInPatient) {
      body.patient_name = bookingForm.elements.patient_name.value.trim();
      body.phone = bookingForm.elements.phone.value.trim();
      body.email = bookingForm.elements.email.value.trim().toLowerCase();
      body.gender = bookingForm.elements.gender.value;
    }

    const submit = bookingForm.querySelector('button[type="submit"]');
    submit.disabled = true;
    submit.textContent = "Submitting…";
    try {
      const result = await api.post("/public/appointments/", body, { noRedirect: true });
      const appt = (result && result.data) || {};
      const confirmText = document.getElementById("booking-confirmation-text");
      confirmText.textContent = appt.reference
        ? `Your appointment (${appt.reference}) with ${appt.doctor_name} on ${appt.appointment_date} at ${appt.appointment_time} is Pending.`
        : "Your appointment request has been submitted.";
      location.hash = "done";
      await refreshSlots();
    } catch (err) {
      showBookingMsg(err.message || "Could not book appointment.", true);
    } finally {
      submit.disabled = false;
      submit.textContent = "Confirm appointment";
    }
  });
}());
