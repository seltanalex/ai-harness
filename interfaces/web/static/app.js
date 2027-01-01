"use strict";
/* Harness dashboard. All dynamic content is inserted with textContent / createElement (no innerHTML). */

const I18N = {
  en: {
    app_title: "Universal JSON AI Harness", tab_overview: "Overview", tab_factories: "Factories", tab_generate: "Generate", tab_jobs: "Jobs",
    rediscover: "Rediscover", factory: "Factory", example: "Example specification", upload: "Or upload a JSON file", spec: "Specification (JSON)",
    validate: "Validate", generate: "Generate", col_job: "Job", col_factory: "Factory", col_status: "Status", col_created: "Created", no_jobs: "No jobs yet.",
    s_factories: "Factories", s_components: "Components", s_jobs: "Jobs", s_ok: "Succeeded", s_failed: "Failed", s_active: "In progress",
    manifest_errors: "Manifest errors", health: "Health check", details: "Details", use: "Use for generation", healthy: "healthy", unhealthy: "unhealthy",
    capabilities: "Capabilities", dependencies: "Dependencies", missing: "Missing packages", examples: "Examples", none: "none", close: "Close",
    view: "View", download: "Download ZIP", valid: "Specification is valid.", invalid: "Specification is invalid:", bad_json: "The JSON is not valid: ",
    started: "Job started: ", choose_example: "— choose an example —", loaded: "File loaded.", error: "Error", result: "Result", output: "Output folder",
    no_token: "No access token. Open the dashboard with the full URL printed by the Harness (it ends with #token=…).", discovery_done: "Discovery completed.",
    unauthorized: "Session token rejected. Restart the dashboard and use the new URL.", version: "Core"
  },
  ar: {
    app_title: "منصة Universal JSON AI Harness", tab_overview: "نظرة عامة", tab_factories: "المصانع", tab_generate: "التوليد", tab_jobs: "المهام",
    rediscover: "إعادة الاكتشاف", factory: "المصنع", example: "مثال جاهز للمواصفات", upload: "أو ارفع ملف JSON", spec: "المواصفات (JSON)",
    validate: "تحقق", generate: "ولّد", col_job: "المهمة", col_factory: "المصنع", col_status: "الحالة", col_created: "الإنشاء", no_jobs: "لا توجد مهام بعد.",
    s_factories: "المصانع", s_components: "المكوّنات", s_jobs: "المهام", s_ok: "ناجحة", s_failed: "فاشلة", s_active: "قيد التنفيذ",
    manifest_errors: "أخطاء ملفات التعريف", health: "فحص الصحة", details: "التفاصيل", use: "استخدمه للتوليد", healthy: "سليم", unhealthy: "غير سليم",
    capabilities: "القدرات", dependencies: "الاعتماديات", missing: "حزم ناقصة", examples: "الأمثلة", none: "لا يوجد", close: "إغلاق",
    view: "عرض", download: "تنزيل ZIP", valid: "المواصفات صحيحة.", invalid: "المواصفات غير صحيحة:", bad_json: "ملف JSON غير صالح: ",
    started: "بدأت المهمة: ", choose_example: "— اختر مثالاً —", loaded: "تم تحميل الملف.", error: "خطأ", result: "النتيجة", output: "مجلد المخرجات",
    no_token: "لا يوجد رمز وصول. افتح اللوحة بالرابط الكامل الذي تطبعه المنصة (ينتهي بـ #token=…).", discovery_done: "اكتمل الاكتشاف.",
    unauthorized: "رُفض رمز الجلسة. أعد تشغيل اللوحة واستخدم الرابط الجديد.", version: "النواة"
  }
};
const STATUS_AR = { succeeded: "ناجحة", failed: "فاشلة", running: "قيد التشغيل", queued: "في الانتظار", interrupted: "متوقفة" };

const state = { lang: "en", token: null, factories: [], examples: [], jobs: [], pollTimer: null, status: null };
const $ = (sel) => document.querySelector(sel);
const t = (k) => (I18N[state.lang][k] ?? I18N.en[k] ?? k);
const statusLabel = (s) => (state.lang === "ar" && STATUS_AR[s]) || s;

function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null) el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  return el;
}
function fill(el, ...kids) {
  el.replaceChildren(...kids.flat().filter((k) => k != null && k !== false).map((k) => (k.nodeType ? k : document.createTextNode(String(k)))));
}
const badge = (status) => h("span", { class: "badge " + status }, statusLabel(status));

// ------------------------------------------------------------------ token
function initToken() {
  const m = location.hash.match(/token=([\w-]+)/);
  if (m) {
    try { sessionStorage.setItem("harness_token", m[1]); } catch (e) { /* storage unavailable */ }
    state.token = m[1];
    history.replaceState(null, "", location.pathname);   // remove token from the address bar
  } else {
    try { state.token = sessionStorage.getItem("harness_token"); } catch (e) { state.token = null; }
  }
}

async function api(path, opts = {}) {
  if (!state.token) throw new Error(t("no_token"));
  const init = { method: opts.method || "GET", headers: { "X-Harness-Token": state.token } };
  if (opts.body !== undefined) { init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(opts.body); }
  const res = await fetch(path, init);
  if (opts.blob && res.ok) return res.blob();
  let data = {};
  try { data = await res.json(); } catch (e) { /* non-JSON error */ }
  if (res.status === 401) throw new Error(t("unauthorized"));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function showBanner(msg) { const b = $("#banner"); b.textContent = msg || ""; b.hidden = !msg; }
const guard = (fn) => async (...a) => { try { showBanner(""); await fn(...a); } catch (e) { showBanner(e.message); } };

// ------------------------------------------------------------------- i18n
function applyLang() {
  document.documentElement.lang = state.lang;
  $("#factory-detail").hidden = true; $("#job-detail").hidden = true;
  document.documentElement.dir = state.lang === "ar" ? "rtl" : "ltr";
  $("#btn-lang").textContent = state.lang === "ar" ? "English" : "عربي";
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  try { localStorage.setItem("harness_lang", state.lang); } catch (e) { /* ignore */ }
  renderAll();
}

// ------------------------------------------------------------------- tabs
function showTab(name) {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll("main > section").forEach((s) => { s.hidden = s.id !== "tab-" + name; });
  if (name === "jobs") loadJobs();
}

// --------------------------------------------------------------- overview
async function loadStatus() {
  state.status = await api("/api/status");
  const f = await api("/api/factories");
  state.factories = f.factories;
  renderOverview(); renderFactories(); renderGenerateFactories();
  await loadExamples();
}

function renderOverview() {
  const s = state.status; if (!s) return;
  $("#core-version").textContent = `${t("version")} v${s.core.version}`;
  const by = s.jobs_by_status || {};
  const active = (by.running || 0) + (by.queued || 0);
  const cards = [[s.factories.length, "s_factories"], [s.components.length, "s_components"], [s.jobs_count, "s_jobs"],
                 [by.succeeded || 0, "s_ok"], [by.failed || 0, "s_failed"], [active, "s_active"]];
  $("#stats").replaceChildren(...cards.map(([n, k]) => h("div", { class: "stat" }, h("div", { class: "n" }, n), h("div", { class: "l" }, t(k)))));
  const errs = s.discovery_errors || [];
  $("#disc-errors").replaceChildren(...(errs.length ? [h("div", { class: "detail" }, h("h2", {}, t("manifest_errors")), h("ul", { class: "plain mono" }, errs.map((e) => h("li", {}, e))))] : []));
}

// -------------------------------------------------------------- factories
function renderFactories() {
  $("#factory-list").replaceChildren(...state.factories.map((f) => {
    const slot = h("div", { class: "health" });
    return h("div", { class: "card" },
      h("h2", {}, f.name), h("div", { class: "id" }, `${f.id} · v${f.version}`),
      h("div", { class: "muted" }, `${t("capabilities")}: ${f.capabilities.length}`), slot,
      h("div", { class: "actions" },
        h("button", { class: "secondary", onclick: guard(async () => {
          const r = await api(`/api/factories/${f.id}/health`, { method: "POST" });
          slot.replaceChildren(badge2(r.ok, `${r.ok ? t("healthy") : t("unhealthy")} · ${r.latency_ms} ms${r.error ? " · " + r.error : ""}`));
        }) }, t("health")),
        h("button", { class: "secondary", onclick: guard(() => showFactory(f.id)) }, t("details")),
        h("button", { class: "primary", onclick: guard(async () => { $("#gen-factory").value = f.id; await loadExamples(); showTab("generate"); }) }, t("use")),
      ));
  }));
}
function badge2(ok, text) { return h("span", { class: "badge " + (ok ? "ok" : "bad") }, text); }

async function showFactory(id) {
  const d = await api(`/api/factories/${id}`);
  const dep = d.dependencies;
  const box = $("#factory-detail"); box.hidden = false;
  fill(box,
    h("h2", {}, `${d.manifest.name} · v${d.manifest.version}`),
    h("h3", {}, t("capabilities")), h("div", { class: "mono" }, (d.manifest.capabilities || []).join(", ") || t("none")),
    h("h3", {}, t("dependencies")),
    h("ul", { class: "plain" }, (dep.packages || []).map((p) => h("li", {}, badge2(p.installed, p.installed ? "OK" : "✖"), " ", p.name, p.version ? " " + p.version : ""))),
    dep.missing.length ? h("p", { class: "muted" }, `${t("missing")}: ${dep.missing.join(", ")}`) : null,
    h("h3", {}, t("examples")), h("div", { class: "mono" }, d.examples.join(", ") || t("none")),
    h("h3", {}, "manifest"), h("pre", {}, JSON.stringify(d.manifest, null, 2)),
    h("div", { class: "row" }, h("button", { onclick: () => { box.hidden = true; } }, t("close"))),
  );
  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// --------------------------------------------------------------- generate
function renderGenerateFactories() {
  const sel = $("#gen-factory"), prev = sel.value;
  sel.replaceChildren(...state.factories.map((f) => h("option", { value: f.id }, `${f.name} (${f.id})`)));
  if (prev && state.factories.some((f) => f.id === prev)) sel.value = prev;
}

async function loadExamples() {
  const id = $("#gen-factory").value; if (!id) return;
  const r = await api(`/api/factories/${id}/examples`);
  state.examples = r.examples;
  $("#gen-example").replaceChildren(h("option", { value: "" }, t("choose_example")),
    ...r.examples.map((e, i) => h("option", { value: String(i) }, e.name)));
}

function currentSpecText() { return $("#gen-json").value.trim(); }
function showResult(text, kind) { const r = $("#gen-result"); r.hidden = !text; r.textContent = text || ""; r.className = "result " + (kind || ""); }
function parseSpec() {
  try { return JSON.parse(currentSpecText()); }
  catch (e) { throw new Error(t("bad_json") + e.message); }
}

async function doValidate() {
  const spec = parseSpec();
  const r = await api("/api/validate", { method: "POST", body: { factory_id: $("#gen-factory").value, specification: spec } });
  if (r.valid) showResult(t("valid"), "ok");
  else showResult(t("invalid") + "\n- " + (r.errors || []).join("\n- "), "bad");
  return r.valid;
}

async function doGenerate() {
  if (!(await doValidate())) return;
  const spec = parseSpec();
  const job = await api("/api/generate", { method: "POST", body: { factory_id: $("#gen-factory").value, specification: spec } });
  showResult(t("started") + job.job_id, "ok");
  showTab("jobs");
}

// ------------------------------------------------------------------- jobs
async function loadJobs() {
  const r = await api("/api/jobs");
  state.jobs = r.jobs;
  renderJobs();
  clearTimeout(state.pollTimer);
  if (state.jobs.some((j) => j.status === "running" || j.status === "queued")) {
    state.pollTimer = setTimeout(guard(async () => { await loadJobs(); await refreshStatus(); }), 1500);
  }
}
async function refreshStatus() { state.status = await api("/api/status"); renderOverview(); }

function renderJobs() {
  const body = $("#jobs-table tbody");
  $("#jobs-empty").hidden = state.jobs.length > 0;
  body.replaceChildren(...state.jobs.map((j) => h("tr", {},
    h("td", { class: "mono" }, j.job_id.slice(0, 8)), h("td", {}, j.factory_id), h("td", {}, badge(j.status)),
    h("td", {}, (j.created_at || "").replace("T", " ").slice(0, 19)),
    h("td", {}, h("button", { class: "secondary", onclick: () => showJob(j) }, t("view"))))));
}

function showJob(j) {
  const box = $("#job-detail"); box.hidden = false;
  const result = j.result ? JSON.stringify(j.result, null, 2) : null;
  fill(box,
    h("h2", {}, `${t("col_job")} ${j.job_id}`),
    h("div", {}, badge(j.status), " ", h("span", { class: "muted" }, j.factory_id)),
    j.output_dir ? h("p", { class: "mono" }, `${t("output")}: ${j.output_dir}`) : null,
    j.error ? h("div", { class: "result bad" }, j.error) : null,
    result ? [h("h3", {}, t("result")), h("pre", {}, result)] : null,
    h("div", { class: "row" },
      j.status === "succeeded" ? h("button", { class: "primary", onclick: guard(() => downloadJob(j)) }, t("download")) : null,
      h("button", { onclick: () => { box.hidden = true; } }, t("close"))),
  );
  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function downloadJob(j) {
  const blob = await api(`/api/jobs/${j.job_id}/download`, { blob: true });
  const a = h("a", { href: URL.createObjectURL(blob), download: `${j.factory_id}-${j.job_id.slice(0, 8)}.zip` });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

// ------------------------------------------------------------------- boot
function renderAll() { renderOverview(); renderFactories(); renderGenerateFactories(); renderJobs(); if (state.factories.length) guard(loadExamples)(); }

function bind() {
  document.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));
  $("#btn-lang").addEventListener("click", () => { state.lang = state.lang === "ar" ? "en" : "ar"; applyLang(); });
  $("#btn-rediscover").addEventListener("click", guard(async () => { await api("/api/rediscover", { method: "POST" }); await loadStatus(); showBanner(""); }));
  $("#gen-factory").addEventListener("change", guard(loadExamples));
  $("#gen-example").addEventListener("change", () => {
    const i = $("#gen-example").value; if (i === "") return;
    $("#gen-json").value = JSON.stringify(state.examples[Number(i)].content, null, 2);
  });
  $("#gen-file").addEventListener("change", async (ev) => {
    const file = ev.target.files[0]; if (!file) return;
    if (file.size > 1_000_000) { showResult("File is larger than 1 MB.", "bad"); return; }
    $("#gen-json").value = await file.text(); showResult(t("loaded"), "ok");
  });
  $("#btn-validate").addEventListener("click", guard(doValidate));
  $("#btn-generate").addEventListener("click", guard(doGenerate));
}

(function main() {
  try { state.lang = localStorage.getItem("harness_lang") || ((navigator.language || "").startsWith("ar") ? "ar" : "en"); } catch (e) { /* ignore */ }
  initToken(); bind();
  applyLang();
  guard(loadStatus)();
})();
