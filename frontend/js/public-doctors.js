(async function () {
  const api = window.MediCareAPI;
  if (!api) return;

  const isInPages = /\/pages\//.test(location.pathname);
  const prefix = isInPages ? "../" : "";
  const pagesPrefix = isInPages ? "" : "pages/";

  const normalize = v => String(v || "").trim().toLowerCase();
  const slugify = v => normalize(v).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const displayDoctor = name => (/^dr\.?\s/i.test(name) ? name : `Dr. ${name}`);
  const doctorAvatar = gender => {
    const file = normalize(gender) === "female" ? "female doctor.png" : "male doctor.png";
    return `${prefix}images/${encodeURIComponent(file)}`;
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

  const homeDeptsGrid = document.getElementById("homepage-departments-grid");
  if (homeDeptsGrid) {
    const accentClasses = ["c-blue", "c-red", "c-green", "c-purple"];
    if (!departments.length) {
      homeDeptsGrid.replaceChildren(Object.assign(document.createElement("p"), { textContent: "No active departments available right now." }));
    } else {
      homeDeptsGrid.replaceChildren(...departments.slice(0, 4).map((dept, idx) => {
        const card = document.createElement("a");
        card.className = `home-dept-card ${accentClasses[idx % accentClasses.length]}`;
        card.href = `${pagesPrefix}our-doctors.html#${slugify(dept.name)}`;

        const h3 = document.createElement("h3");
        h3.textContent = dept.name;

        const desc = document.createElement("p");
        desc.textContent = dept.description || `Specialist care in ${dept.name}.`;

        const metaBits = [];
        if (dept.location) metaBits.push(dept.location);
        if (dept.doctors_count !== undefined) metaBits.push(`${dept.doctors_count} doctor(s)`);
        const meta = document.createElement("p");
        meta.className = "meta";
        meta.textContent = metaBits.join(" • ");

        card.append(h3, desc);
        if (metaBits.length) card.append(meta);
        return card;
      }));
    }
  }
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
        card.className = "home-doc-card";
        const img = document.createElement("img");
        img.src = doctorAvatar(d.gender);
        img.alt = displayDoctor(d.full_name);
        const h3 = document.createElement("h3");
        h3.textContent = displayDoctor(d.full_name);
        const spec = document.createElement("p");
        spec.className = "spec";
        spec.textContent = [d.specialization, d.department_name].filter(Boolean).join(" — ");
        const qual = document.createElement("p");
        qual.className = "qual";
        qual.textContent = d.qualification || (d.available_days ? `Days: ${d.available_days}` : "");
        card.append(img, h3, spec);
        if (qual.textContent) card.append(qual);
        return card;
      }));
    };
    renderHomeDoctors();
    if (homeDocSearch) {
      homeDocSearch.addEventListener("input", () => renderHomeDoctors(homeDocSearch.value));
    }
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
        img.src = doctorAvatar(d.gender);
        img.alt = displayDoctor(d.full_name);

        const h3 = document.createElement("h3");
        h3.textContent = displayDoctor(d.full_name);

        const spec = document.createElement("p");
        spec.textContent = [d.specialization, d.department_name].filter(Boolean).join(" — ");

        const extra = document.createElement("p");
        extra.textContent = d.available_days ? `Days: ${d.available_days}` : "";

        card.append(img, h3, spec);
        if (d.available_days) card.append(extra);
        return card;
      }));

      const applyFilter = () => {
        const slug = decodeURIComponent(location.hash.slice(1) || "all");
        doctorList.querySelectorAll("article").forEach(card => {
          card.hidden = slug !== "all" && slug !== "" && card.dataset.deptSlug !== slug;
        });
        filtersBar.querySelectorAll("a").forEach(link => {
          const target = link.getAttribute("href").slice(1);
          const isActive = (slug === "" && target === "all") || slug === target;
          link.style.background = isActive ? "var(--blue)" : "";
          link.style.color = isActive ? "#fff" : "";
          link.style.borderColor = isActive ? "var(--blue)" : "";
        });
      };
      window.addEventListener("hashchange", applyFilter);
      applyFilter();
    }
  }
}());
