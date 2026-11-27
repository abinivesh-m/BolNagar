/* ==========================================================================
   BolNagar ward dashboard.
   Reads the same SQLite the voice console writes to. No build step.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const STATUSES = ["filed", "assigned", "in_progress", "resolved"];
  const STATUS_TEXT = {
    filed: "Filed",
    assigned: "Assigned",
    in_progress: "In progress",
    resolved: "Resolved",
  };
  const LANG_TEXT = { en: "English", ta: "Tamil", hi: "Hindi", mr: "Marathi" };

  const el = {
    total: $("#kpiTotal"),
    open: $("#kpiOpen"),
    urgent: $("#kpiUrgent"),
    overdue: $("#kpiOverdue"),
    voice: $("#kpiVoice"),
    resolve: $("#kpiResolve"),
    body: $("#queueBody"),
    count: $("#queueCount"),
    catBars: $("#catBars"),
    langBars: $("#langBars"),
    sms: $("#smsList"),
    filters: $("#filters"),
    refresh: $("#refreshBtn"),
    seed: $("#seedBtn"),
    mapWrap: $("#mapWrap"),
    mapCount: $("#mapCount"),
    areaRow: $("#areaFilterRow"),
    areaClear: $("#areaFilterClear"),
  };

  let filter = "";
  let area = "";
  let meta = null;

  const escapeHtml = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));

  async function api(path, body, method) {
    const res = await fetch(path, {
      method: method || (body ? "POST" : "GET"),
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) throw new Error(`Request failed (${res.status})`);
    return res.json();
  }

  function renderKpis(summary) {
    el.total.textContent = summary.total;
    el.open.textContent = `${summary.open} still open`;
    el.urgent.textContent = summary.urgent_open;
    el.overdue.textContent = summary.overdue;
    el.voice.textContent = `${summary.voice_share}%`;
    el.resolve.textContent = summary.avg_resolution_hours == null
      ? "—"
      : `${summary.avg_resolution_hours}h`;
  }

  function renderBars(target, rows, key, opts) {
    if (!rows || !rows.length) {
      target.innerHTML = '<p class="muted">Nothing yet.</p>';
      return;
    }
    const max = Math.max(...rows.map((r) => r.count));
    target.innerHTML = rows.map((row, i) => {
      const name = opts && opts.labels ? (opts.labels[row[key]] || row[key]) : row[key];
      const pct = max ? Math.round((row.count / max) * 100) : 0;
      const coral = opts && opts.alternate && i % 3 === 1;
      return `<div class="bar-row">
        <span>${escapeHtml(name)}</span>
        <span class="bar-track"><i class="bar-fill ${coral ? "is-coral" : ""}" style="width:${pct}%"></i></span>
        <b>${row.count}</b>
      </div>`;
    }).join("");
  }

  /* --------------------------------------------------------------- SLA clock */
  function slaState(dueAt, status) {
    if (!dueAt) return { text: "—", cls: "" };
    if (status === "resolved") return { text: "closed", cls: "" };
    const diff = new Date(dueAt).getTime() - Date.now();
    const hours = diff / 36e5;
    if (diff < 0) {
      const late = Math.abs(hours);
      return {
        text: late < 24 ? `${Math.round(late)}h late` : `${Math.round(late / 24)}d late`,
        cls: "is-late",
      };
    }
    if (hours < 1) return { text: `${Math.max(1, Math.round(hours * 60))}m left`, cls: "is-soon" };
    if (hours < 48) return { text: `${Math.round(hours)}h left`, cls: hours < 6 ? "is-soon" : "" };
    return { text: `${Math.round(hours / 24)}d left`, cls: "" };
  }

  /* ------------------------------------------------------------------- queue */
  function renderQueue(items) {
    el.count.textContent = `${items.length} shown${area ? ` · ${area}` : ""}`;
    if (!items.length) {
      el.body.innerHTML = '<tr><td colspan="8" class="empty-row">No complaints in this view yet. File one from the voice console, or load demo data.</td></tr>';
      return;
    }
    el.body.innerHTML = items.map((c) => {
      const due = (c.due_at || "").slice(0, 10);
      const sla = slaState(c.due_at, c.status);
      const options = STATUSES.map((s) => (
        `<option value="${s}" ${s === c.status ? "selected" : ""}>${STATUS_TEXT[s]}</option>`
      )).join("");
      return `<tr data-ref="${escapeHtml(c.ref)}">
        <td class="ref-cell">${escapeHtml(c.ref)}</td>
        <td>${escapeHtml(c.category_label || c.category)}</td>
        <td>${escapeHtml(c.area)}</td>
        <td>${escapeHtml(LANG_TEXT[c.language] || c.language)}</td>
        <td class="${sla.cls === "is-late" ? "is-overdue" : ""}">${escapeHtml(due)}</td>
        <td><span class="sla ${sla.cls}">${escapeHtml(sla.text)}</span></td>
        <td><span class="sev ${c.severity === "urgent" ? "is-urgent" : ""}">${c.severity === "urgent" ? "Urgent" : "Normal"}</span></td>
        <td><select aria-label="Status for ${escapeHtml(c.ref)}" data-ref="${escapeHtml(c.ref)}">${options}</select></td>
      </tr>`;
    }).join("");

    el.body.querySelectorAll("select").forEach((select) => {
      select.addEventListener("change", async () => {
        const ref = select.dataset.ref;
        select.disabled = true;
        try {
          await api(`/api/admin/complaints/${encodeURIComponent(ref)}/status`, { status: select.value });
          await load();
        } catch (_) {
          select.disabled = false;
        }
      });
    });
  }

  function renderSms(items) {
    if (!items.length) {
      el.sms.innerHTML = '<li class="muted">No messages yet.</li>';
      return;
    }
    el.sms.innerHTML = items.map((m) => `<li>
      <b>${escapeHtml(m.complaint_ref)}</b>
      <p>${escapeHtml(m.body)}</p>
    </li>`).join("");
  }

  /* --------------------------------------------------------------- ward map */
  function renderMap(hotspots) {
    if (!hotspots || !hotspots.length) {
      el.mapWrap.innerHTML = '<p class="map-empty">No reports yet. The map fills as complaints arrive.</p>';
      el.mapCount.textContent = "0 areas";
      return;
    }
    const max = Math.max(...hotspots.map((h) => h.count));
    const dots = hotspots.map((h) => {
      const r = 2.2 + (h.count / max) * 4.4;
      const label = h.area.length > 15 ? `${h.area.slice(0, 14)}…` : h.area;
      return `<g class="hotspot ${h.urgent ? "is-urgent" : ""}" data-area="${escapeHtml(h.area)}"
                 tabindex="0" role="button" aria-label="${escapeHtml(h.area)}: ${h.count} reports">
        <circle class="halo" cx="${h.x}" cy="${h.y}" r="${(r * 2.1).toFixed(1)}"></circle>
        <circle class="dot" cx="${h.x}" cy="${h.y}" r="${r.toFixed(1)}"></circle>
        <text x="${h.x}" y="${(h.y - r - 2).toFixed(1)}" text-anchor="middle">${escapeHtml(label)}</text>
      </g>`;
    }).join("");

    el.mapWrap.innerHTML = `<svg viewBox="0 0 100 100" role="img" aria-label="Schematic ward map of complaint hotspots">
      <g class="map-grid">${[10, 20, 30, 40, 50, 60, 70, 80, 90]
        .map((v) => `<line x1="0" y1="${v}" x2="100" y2="${v}"></line><line x1="${v}" y1="0" x2="${v}" y2="100"></line>`)
        .join("")}</g>
      <rect class="map-park" x="62" y="12" width="24" height="18" rx="3"></rect>
      <path class="map-water" d="M-2 74 C 18 66, 30 84, 52 76 S 86 62, 104 70 L 104 104 L -2 104 Z"></path>
      <path class="map-road" d="M0 40 C 22 34, 40 52, 60 44 S 88 30, 100 36"></path>
      <path class="map-road" d="M28 0 C 32 26, 24 46, 34 68 S 40 90, 38 100"></path>
      <path class="map-road" d="M0 88 C 24 82, 52 94, 78 84 S 96 76, 100 78"></path>
      ${dots}
    </svg>`;
    el.mapCount.textContent = `${hotspots.length} areas`;

    el.mapWrap.querySelectorAll(".hotspot").forEach((node) => {
      const pick = () => setArea(node.dataset.area);
      node.addEventListener("click", pick);
      node.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); pick(); }
      });
    });
  }

  function setArea(next) {
    area = area === next ? "" : next;
    el.areaRow.hidden = !area;
    if (area) el.areaClear.textContent = `Area: ${area} ✕`;
    load();
  }

  /* -------------------------------------------------------------------- load */
  async function load() {
    try {
      const query = new URLSearchParams();
      if (filter) query.set("status", filter);
      if (area) query.set("area", area);
      const suffix = query.toString() ? `?${query}` : "";

      const [summary, queue, sms] = await Promise.all([
        api("/api/admin/summary"),
        api(`/api/admin/complaints${suffix}`),
        api("/api/admin/sms"),
      ]);
      if (!meta) {
        try { meta = await api("/api/meta"); } catch (_) { meta = null; }
      }

      renderKpis(summary);
      renderQueue(queue.items);
      renderSms(sms.items);
      renderMap(summary.hotspots);
      renderBars(el.catBars, summary.by_category, "category", {
        labels: meta ? meta.category_labels.en : null,
      });
      renderBars(el.langBars, summary.by_language, "language", {
        labels: LANG_TEXT,
        alternate: true,
      });
    } catch (err) {
      el.body.innerHTML = '<tr><td colspan="8" class="empty-row">Could not reach the API. Is the server running?</td></tr>';
    }
  }

  el.filters.addEventListener("click", (event) => {
    const btn = event.target.closest(".filter");
    if (!btn) return;
    filter = btn.dataset.status;
    el.filters.querySelectorAll(".filter").forEach((b) => b.classList.toggle("is-active", b === btn));
    load();
  });

  el.areaClear.addEventListener("click", () => setArea(area));
  el.refresh.addEventListener("click", load);

  el.seed.addEventListener("click", async () => {
    el.seed.disabled = true;
    try {
      await api("/api/admin/seed", {});
      await load();
    } finally {
      el.seed.disabled = false;
    }
  });

  load();
  setInterval(load, 10000);
})();
