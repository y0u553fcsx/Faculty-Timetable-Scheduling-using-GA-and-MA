"use strict";
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "—").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const pages = {
  dashboard: ["▦", "Dashboard"],
  datasets: ["▤", "Datasets"],
  lab: ["⌬", "Algorithm laboratory"],
  viewer: ["▥", "Timetable viewer"],
  comparison: ["▧", "Performance comparison"],
  settings: ["⚙", "Settings"],
};
let S,
  runId,
  compareIds = null,
  filters = {},
  busy = false;
const ds = () => S.datasets.find((d) => d.id === S.settings.dataset);
const status = (s) =>
  s.enabled
    ? "Verified"
    : {
        source_missing: "Source unavailable",
        unverified: "Awaiting verification",
        pending: "Pending implementation",
      }[s.status] || "Awaiting verification";
const link = (page, label, primary = false) =>
  `<a class="button ${primary ? "primary" : ""}" href="#${page}">${label}</a>`;
const stat = (name, value) =>
  `<div class="card stat"><span>${name}</span><strong>${esc(value)}</strong></div>`;
const heading = (title, sub) => `<h1>${title}</h1><p class="intro">${sub}</p>`;
const table = (heads, rows) =>
  `<div class="scroll"><table><thead><tr>${heads.map((h) => "<th>" + h + "</th>").join("")}</tr></thead><tbody>${rows.map((r) => "<tr>" + r.map((x) => "<td>" + x + "</td>").join("") + "</tr>").join("")}</tbody></table></div>`;
const selectDataset = () =>
  `<label>Active dataset<select id="dataset" ${S.datasets.length ? "" : "disabled"}>${S.datasets.length ? S.datasets.map((d) => `<option value="${d.id}" ${ds()?.id === d.id ? "selected" : ""}>${esc(d.name)}</option>`).join("") : "<option>No dataset loaded</option>"}</select></label>`;
const datasetName = (id) => esc(S.datasets.find((d) => d.id === id)?.name);
async function api(path, body) {
  const r = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await r.json();
  if (!r.ok) throw Error(data.error || "Request failed");
  return data;
}
function cards() {
  return (
    '<div class="cards">' +
    Object.entries(S.algorithms)
      .map(
        ([k, s]) =>
          `<div class="card"><div class="row"><span class="code">${k}</span><span class="badge">${status(s)}</span></div><h3>${s.name}</h3><p>${s.summary}</p><div class="actions">${link("lab/" + k, "Configure ↗")}<button data-launch="${k}" ${s.enabled && ds() ? "" : "disabled"}>Run</button></div></div>`,
      )
      .join("") +
    "</div>"
  );
}
function dashboard() {
  const last = S.runs[0],
    perfect = S.runs.find((r) => r.penalty === 0);
  return `<div class="hero"><div><div class="eyebrow">GROUP 40 &nbsp; / &nbsp; PHASE II</div><h1>Faculty timetable<br>scheduling</h1><p>Generate and compare faculty timetables using evolutionary algorithms and local search.</p>${link("datasets", "Manage datasets ↗", true)} &nbsp;${link("lab", "Open laboratory")}</div><div class="art" aria-hidden="true">${"<i></i>".repeat(30)}</div></div><div class="stats">${stat("Selected dataset", ds()?.name || "None selected")}${stat("Completed runs", S.runs.length)}${stat("Latest penalty", last?.penalty)}${stat("Latest runtime", last ? last.ms.toFixed(1) + " ms" : null)}</div><h2>Algorithm laboratory</h2>${cards()}<div class="split"><section><h2>Recent experiments</h2>${
    last
      ? table(
          ["Run", "Algorithm", "Penalty"],
          S.runs.slice(0, 5).map((r) => [r.id, r.algorithm, r.penalty]),
        )
      : '<p class="empty">Completed runs will appear here.</p>'
  }</section><section><h2>Latest successful timetable</h2><p class="empty">${perfect ? "Run " + perfect.id + " · " + perfect.algorithm : "No zero-penalty timetable recorded."}</p>${perfect ? `<button data-view="${perfect.id}">Inspect timetable</button>` : link("viewer", "Timetable viewer ↗")}</section></div>`;
}
function datasets() {
  return (
    heading(
      "Dataset management",
      "Import a faculty JSON instance, inspect its structure and select it for experiments.",
    ) +
    `<section><div class="row"><div><h2>Faculty datasets</h2>${selectDataset()}</div><label>Upload JSON<input type="file" id="upload" accept=".json,application/json"></label></div><p>Accepts JSON files up to 4 MB. Identical content is stored once.</p></section>` +
    (ds()
      ? `<div class="stats">${Object.entries(ds().counts)
          .map(([k, v]) => stat(k, v))
          .join(
            "",
          )}</div><section><h2>Dataset preview</h2><pre id="preview">Loading…</pre></section>`
      : '<section><h2>Dataset preview</h2><p class="empty">Import a dataset to see its records and counts.</p></section>') +
    `<section><div class="row"><h2>ITC-2007 import</h2><span class="badge">${status(S.parser)}</span></div><p>Convert benchmark instances to the faculty dataset format. Parser owner: Zainab Sabit.</p>${S.parser.enabled ? '<label>Import benchmark<input type="file" id="benchmark"></label>' : "<button disabled>Import benchmark</button>"}</section>`
  );
}
function chart(hist = []) {
  if (!hist.length) return '<p class="empty">No recorded penalty samples.</p>';
  const peak = hist.reduce((m, x) => Math.max(m, x[1]), 1);
  return (
    '<div class="chart">' +
    hist
      .map(
        ([x, y]) =>
          `<button style="height:${Math.max(3, (100 * y) / peak)}%" title="Step ${esc(x)} · Penalty ${esc(y)}" aria-label="Step ${esc(x)}, penalty ${esc(y)}" data-point="${esc(x)} · Penalty ${esc(y)}"></button>`,
      )
      .join("") +
    "</div>"
  );
}
function config(k) {
  const s = S.algorithms[k];
  return Object.entries(s.parameters)
    .map(
      ([key, m]) =>
        `<label>${esc(m.label || key)}<input data-param="${esc(key)}" type="number" value="${m.default}" min="${m.min}" max="${m.max}" step="any" ${s.enabled ? "" : "disabled"}></label>`,
    )
    .join("");
}
function telemetry(k, r) {
  const metrics =
    k === "HC"
      ? ["Attempts"]
      : k === "GA"
        ? ["Population size", "Generation", "Elite count"]
        : [
            "Population size",
            "Generation",
            "Children improved",
            "Local penalty reduction",
          ];
  return (
    '<div class="stats">' +
    metrics.map((label) => stat(label, r?.metrics?.[label])).join("") +
    "</div>"
  );
}
function algo(k) {
  const s = S.algorithms[k],
    r = S.runs.find((r) => r.algorithm === k);
  return (
    heading(s.name, s.summary) +
    `<section><div class="row"><h2>Methodology</h2><span class="badge">${status(s)}</span></div><p>${s.owner}</p><ol class="steps">${s.steps.map((x) => "<li>" + x + "</li>").join("")}</ol><p>${s.enabled ? "Verified adapter connected." : k === "HC" ? "The report includes move and local-search extracts. The complete solver is required for verification." : "Execution will become available once the team supplies and verifies the implementation."}</p></section><div class="split"><section><h2>Experiment configuration</h2>${selectDataset()}${config(k)}<p>${k === "HC" ? "Documented setup: 10 seconds, seeds 1–100 and a history sample every 1,000 attempts." : "Population and generation parameters depend on the solver adapter."}</p>${k === "MA" ? "<h3>Local search configuration</h3><p>Child selection and improvement budgets await the adapter.</p>" : ""}<label>Number of runs<input id="repeats" type="number" min="1" max="100" value="1" ${s.enabled ? "" : "disabled"}></label><button id="run" data-algo="${k}" ${s.enabled && ds() && !busy ? "" : "disabled"}>Run experiment</button></section><section><h2>Best penalty history</h2>${chart(r?.history)}</section></div><section><h2>Execution statistics</h2>${r ? table(["Penalty", "Hard violations", "Soft penalty", "Time (ms)"], [[r.penalty, r.hard, r.soft, r.ms.toFixed(2)]]) : '<p class="empty">Awaiting the first verified run.</p>'}<h3>${k === "HC" ? "Moves and acceptance" : "Population and generation tracking"}</h3>${telemetry(k, r)}<pre>${esc(r?.events ? JSON.stringify(r.events, null, 2) : "No recorded events.")}</pre>${r?.initial ? "<details><summary>Initial timetable</summary><pre>" + esc(JSON.stringify(r.initial, null, 2)) + "</pre></details>" : ""}<h3>Final timetable</h3>${r ? `<button data-view="${r.id}">Inspect result</button>` : "<p>No generated timetable.</p>"}</section>`
  );
}
function viewer() {
  const r = S.runs.find((x) => x.id === runId) || S.runs[0];
  let body = heading(
    "Timetable viewer",
    "Inspect weekly assignments and the hard constraints associated with each class.",
  );
  if (!r)
    return (
      body +
      '<section><h2>Weekly timetable</h2><p class="empty">No generated timetables. A completed experiment supplies the days, periods and assignments for this grid.</p>' +
      link("lab", "Open laboratory ↗") +
      "</section>"
    );
  runId = r.id;
  const days = [...new Set(r.calendar.map((x) => x[0]))],
    periods = [...new Set(r.calendar.map((x) => x[1]))];
  return (
    body +
    `<section><label>Experiment result<select id="result">${S.runs.map((x) => `<option value="${x.id}" ${r.id === x.id ? "selected" : ""}>#${x.id} · ${x.algorithm} · ${datasetName(x.dataset)}</option>`).join("")}</select></label>` +
    ["lecturer", "room", "group"]
      .map(
        (k) =>
          `<label>${k}<select data-filter="${k}"><option value="">All</option>${[...new Set(r.rows.map((x) => x[k]))].map((v) => `<option ${filters[k] === v ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>`,
      )
      .join("") +
    "<p>Red borders indicate hard violations. Select a class for details.</p>" +
    table(
      ["Period", ...days.map(esc)],
      periods.map((p) => [
        esc(p),
        ...days.map((d) =>
          r.rows
            .map((x, i) =>
              x.day === d &&
              x.period === p &&
              Object.entries(filters).every(([k, v]) => !v || x[k] === v)
                ? `<button class="session ${x.issues.length ? "conflict" : ""}" data-class="${i}"><strong>${esc(x.class)}</strong><br>${esc(x.lecturer)} · ${esc(x.room)}<br>${esc(x.group)} ${x.issues.length ? " · ⚠" : ""}</button>`
                : "",
            )
            .join(""),
        ),
      ]),
    ) +
    "</section>"
  );
}
const mean = (xs) =>
  xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
function comparison() {
  let list = S.runs.filter((r) => compareIds === null || compareIds.has(r.id));
  let groups = [];
  for (const k of Object.keys(S.algorithms)) {
    let rows = list.filter((r) => r.algorithm === k);
    for (const id of new Set(rows.map((r) => r.dataset))) {
      let rr = rows.filter((r) => r.dataset === id);
      groups.push({
        k,
        id,
        rr,
        ms: mean(rr.map((r) => r.ms)),
        mb: mean(rr.map((r) => r.memory_mb).filter(Number.isFinite)),
        p: mean(rr.map((r) => r.penalty)),
        success: (100 * rr.filter((r) => r.penalty === 0).length) / rr.length,
      });
    }
  }
  return (
    heading(
      "Performance comparison",
      "Compare recorded runs on the same dataset. Success is the percentage of runs reaching zero penalty.",
    ) +
    `<section><h2>Experiment selection</h2>${S.runs.length ? S.runs.map((r) => `<label><span><input type="checkbox" data-compare="${r.id}" ${list.includes(r) ? "checked" : ""}> #${r.id} · ${r.algorithm} · ${datasetName(r.dataset)}</span></label>`).join("") : '<p class="empty">No experiment results available for comparison.</p>'}</section><section><h2>Algorithm comparison</h2>${table(
      [
        "Method",
        "Dataset",
        "Runs",
        "Mean ms",
        "Mean MB¹",
        "Mean penalty",
        "Success",
        "Best penalty",
      ],
      [
        ...groups.map((g) => [
          g.k,
          datasetName(g.id),
          g.rr.length,
          g.ms.toFixed(2),
          g.mb?.toFixed(2) || "—",
          g.p.toFixed(1),
          g.success.toFixed(1) + "%",
          Math.min(...g.rr.map((r) => r.penalty)),
        ]),
        ...Object.keys(S.algorithms)
          .filter((k) => !groups.some((g) => g.k === k))
          .map((k) => [
            k,
            status(S.algorithms[k]),
            "—",
            "—",
            "—",
            "—",
            "—",
            "—",
          ]),
      ],
    )}<p class="caption">¹ Mean of reported memory measurements only.</p></section><div class="split"><section><h2>Scalability</h2><p>Mean runtime by dataset size</p>${groups.length ? groups.map((g) => `<div>${g.k} · ${datasetName(g.id)} · ${S.datasets.find((d) => d.id === g.id).counts.classes} classes · ${g.ms.toFixed(2)} ms<div class="bar" style="width:${(100 * g.ms) / Math.max(1, ...groups.map((i) => i.ms))}%"></div></div>`).join("") : '<p class="empty">Awaiting measured runtimes.</p>'}</section><section><h2>Convergence</h2>${list.length ? list.map((r) => "<h3>" + r.algorithm + " · #" + r.id + "</h3>" + chart(r.history)).join("") : chart()}</section></div>`
  );
}
function settings() {
  return (
    heading(
      "Experiment settings",
      "Select the shared dataset and open an algorithm’s supported run configuration.",
    ) +
    `<section><h2>Workspace dataset</h2>${selectDataset()}</section><section><h2>Algorithm parameters</h2><p>Time limits, seeds and repeat counts are configured on each verified algorithm’s page.</p></section>` +
    cards()
  );
}
async function render() {
  const [key, sub] = location.hash.slice(1).split("/"),
    page = pages[key] ? key : "dashboard";
  $("nav").innerHTML = Object.entries(pages)
    .map(
      ([k, [icon, name]]) =>
        `<a href="#${k}" class="${k === page ? "active" : ""}" ${k === page ? 'aria-current="page"' : ""}><b aria-hidden="true">${icon}</b>${name}</a>`,
    )
    .join("");
  $("crumb").textContent = pages[page][1];
  $("page").innerHTML = {
    dashboard,
    datasets,
    lab: () =>
      S.algorithms[sub]
        ? algo(sub)
        : heading(
            "Algorithm laboratory",
            "Explore each search method, its configuration and its implementation status.",
          ) + cards(),
    viewer,
    comparison,
    settings,
  }[page]();
  if (page === "datasets" && ds()) {
    const node = $("preview");
    try {
      node.textContent = JSON.stringify(
        await api("dataset/" + ds().id),
        null,
        2,
      );
    } catch (e) {
      node.textContent = e.message;
    }
  }
}
function message(s) {
  $("notice").textContent = s;
}
function details(title, value) {
  $("details").innerHTML =
    "<h2>" + esc(title) + "</h2><pre>" + esc(value) + "</pre>";
  document.querySelector("dialog").showModal();
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b || b.disabled) return;
  try {
    if (b.id === "close") document.querySelector("dialog").close();
    if (b.dataset.view) {
      runId = Number(b.dataset.view);
      filters = {};
      location.hash = "viewer";
    }
    if (b.dataset.class !== undefined) {
      const x = S.runs.find((r) => r.id === runId).rows[
        Number(b.dataset.class)
      ];
      details(x.class, JSON.stringify(x, null, 2));
    }
    if (b.dataset.point) details("Recorded sample", b.dataset.point);
    if ((b.id === "run" || b.dataset.launch) && !busy) {
      busy = true;
      b.disabled = true;
      message("Experiment running…");
      try {
        S = await api("run", {
          algorithm: b.dataset.algo || b.dataset.launch,
          dataset: ds().id,
          repeats: b.dataset.launch ? 1 : Number($("repeats").value),
          parameters: b.dataset.launch
            ? Object.fromEntries(
                Object.entries(S.algorithms[b.dataset.launch].parameters).map(
                  ([k, v]) => [k, v.default],
                ),
              )
            : Object.fromEntries(
                [...document.querySelectorAll("[data-param]")].map((i) => [
                  i.dataset.param,
                  Number(i.value),
                ]),
              ),
        });
        message("Experiment complete.");
      } finally {
        busy = false;
        S = await api("state");
        await render();
      }
    }
  } catch (err) {
    message(err.message);
  }
});
document.addEventListener("change", async (e) => {
  let i = e.target;
  try {
    if (["upload", "benchmark"].includes(i.id) && i.files.length) {
      const f = i.files[0];
      if (f.size > 4000000) throw Error("Dataset exceeds the 4 MB limit.");
      message("Validating dataset…");
      S = await api(i.id === "benchmark" ? "benchmark" : "import", {
        name: f.name,
        raw: await f.text(),
      });
      message("Dataset validated and selected.");
    }
    if (i.id === "dataset") S = await api("select", { dataset: i.value });
    if (i.id === "result") {
      runId = Number(i.value);
      filters = {};
    }
    if (i.dataset.filter) filters[i.dataset.filter] = i.value;
    if (i.dataset.compare) {
      if (compareIds === null) compareIds = new Set(S.runs.map((r) => r.id));
      compareIds[i.checked ? "add" : "delete"](Number(i.dataset.compare));
    }
    if (!i.matches("[data-param],#repeats")) await render();
  } catch (err) {
    message(err.message);
    if (i.id === "upload") i.value = "";
  }
});
window.addEventListener("hashchange", () => {
  message("");
  render();
});
api("state")
  .then((s) => {
    S = s;
    render();
  })
  .catch((e) => message("Could not open workspace: " + e.message));
