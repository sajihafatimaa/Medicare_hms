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
    node.style.color = isError ? "#9b2525" : "#6b7589";
    node.style.marginBottom = msg ? "12px" : "0";
  }

  function showBillItemsModal(bill) {
    const box = el("div", { class: "modal-box", style: "width:620px" });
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
      el("div", { class: "modal-actions" },
        el("button", { class: "btn btn-light", type: "button", text: "Close", onclick: () => root.remove() })
      )
    );
    document.body.append(root);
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
        ["Reason", r => text(r.reason)],
        ["Status", r => pill(r.status)],
        ["Remarks", r => text(r.admin_remarks)],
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
        ["Items", r => el("a", {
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
    const status = $("[data-section-status]", section);
    const table = $("table", section);
    const empty = $("[data-empty]", section);
    const pager = $("[data-pager]", section);

    showStatus(status, `Loading ${name}…`);
    empty.hidden = true;
    table.replaceChildren();
    pager.replaceChildren();

    try {
      const result = await api.get(`${cfg.endpoint}?page=${page}&page_size=10`);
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

  function switchTab(name) {
    if (!SECTIONS[name]) name = "appointments";
    document.querySelectorAll("#patient-tabs a[data-tab]").forEach(a => {
      a.classList.toggle("active", a.dataset.tab === name);
    });
    document.querySelectorAll("[data-panel]").forEach(panel => {
      panel.hidden = panel.dataset.panel !== name;
    });
    const menuToggle = document.getElementById("menu");
    if (menuToggle) menuToggle.checked = false;
    loadSection(name, 1);
  }

  document.querySelectorAll("#patient-tabs a[data-tab]").forEach(a => {
    a.addEventListener("click", e => {
      e.preventDefault();
      history.replaceState(null, "", `#${a.dataset.tab}`);
      switchTab(a.dataset.tab);
    });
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
      const dash = await api.get("/patient/dashboard/");
      const data = dash.data || dash;
      const p = data.patient || {};
      const s = data.summary || {};

      const fullName = p.full_name || me.full_name || "Patient";
      $("#patient-greeting").textContent = `Welcome, ${fullName}`;
      $("#patient-code-label").textContent = `Patient ID: ${p.code || "—"}`;
      $("#patient-name").textContent = fullName;
      $("#patient-id-badge").textContent = `Patient ID: ${p.code || "—"}`;
      $("#patient-avatar").textContent = fullName.split(/\s+/).slice(0, 2).map(x => x[0]).join("").toUpperCase() || "PT";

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

      const initialTab = location.hash.replace("#", "") || "appointments";
      switchTab(initialTab);
    } catch (error) {
      showStatus(topStatus, `Could not load patient portal: ${error.message}`, true);
    }
  }

  init();
}());
