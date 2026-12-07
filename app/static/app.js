/* CloudNativePG Studio: front end. Plain JS, no build step. */
const S = { content: null, state: null, tab: "intro", ran: {}, jobs: {}, running: 0 };
const tickets = ordered();

/* ─────────────── boot ─────────────── */
async function boot() {
  $("#sql-open").addEventListener("click", openSqlConsole);
  $("#shell-open").addEventListener("click", openShellConsole);
  $("#live-toggle").addEventListener("click", () => setLive(!$("#layout").classList.contains("nolive") ? false : true));
  Live.mount($("#live"));
  try { setLive(localStorage.getItem("live") !== "off"); } catch { setLive(true); }
  S.content = await api("/api/content");
  buildTabs();
  const want = location.hash.slice(1);
  show(S.content.tabs.some((t) => t.id === want) ? want : "intro");
  await refresh();
  const poll = async () => { await refresh(); setTimeout(poll, S.running ? 600 : 1200); };   // faster while a step runs, never two polls at once
  setTimeout(poll, 1200);
  $("#reset-btn").addEventListener("click", resetDemo);
  const again = () => { if (!document.hidden) refresh({ fresh: true }); };                     // a tab that was hidden or unfocused catches up at once
  document.addEventListener("visibilitychange", again); window.addEventListener("focus", again);
  if (new URLSearchParams(location.search).has("shell")) openShellConsole();
  if (new URLSearchParams(location.search).has("sql")) openSqlConsole();   // deep link, also handy for screenshots
  const fit = () => document.documentElement.style.setProperty("--top-h", $(".top").offsetHeight + "px");
  fit(); window.addEventListener("resize", fit);
}

function setLive(on) {
  $("#layout").classList.toggle("nolive", !on);
  $("#live-toggle").setAttribute("aria-pressed", String(on));
  try { localStorage.setItem("live", on ? "on" : "off"); } catch { /* private window */ }
  if (on && S.state) Live.update(S.state);
}

async function refresh({ fresh = false } = {}) {
  const ticket = tickets.next();
  let st;
  try { st = await api(fresh ? "/api/state?fresh=1" : "/api/state"); } catch { st = { connected: false, t: Date.now() / 1000, nodes: [], pods: [], clusters: [], backups: [], done: {} }; }
  if (!tickets.accept(ticket)) return;                    // a newer answer was already applied
  S.state = st;
  renderPills(); markTabs(); markSteps(); fillChecks(); markReset();
  if (!$("#layout").classList.contains("nolive")) Live.update(S.state);
}

function renderPills() {
  const st = S.state, box = $("#pills"); box.innerHTML = "";
  const pill = (cls, text) => box.append(h("span", { class: "pill " + cls }, h("i"), text));
  if (!st || !st.connected) return pill("bad", "kind cluster unreachable");
  const ok = st.clusters.filter((c) => c.phase.startsWith("Cluster in healthy state")).length;
  pill("ok", `kind · ${st.nodes.length} nodes`);
  pill(st.ops.cnpg ? "ok" : "warn", st.ops.cnpg ? "CNPG operator" : "operator not installed");
  pill(st.ops.barman ? "ok" : "warn", st.ops.barman ? "Barman Cloud" : "Barman plugin off");
  pill(st.ops.klio ? "ok" : "warn", st.ops.klio ? "Klio" : "Klio off");
  if (st.clusters.length) pill(ok === st.clusters.length ? "ok" : "warn", `${ok}/${st.clusters.length} clusters healthy`);
}

/* ─────────────── tabs ─────────────── */
function buildTabs() {
  const nav = $("#tabs"); nav.innerHTML = "";
  const add = (id, n, label) => nav.append(h("button", {
    class: "tab", role: "tab", id: "tab-" + id, "aria-selected": "false", onclick: () => show(id),
  }, h("span", { class: "n" }, n), label, h("span", { class: "tick", title: "all steps done" })));
  add("intro", "00", "Intro");
  S.content.tabs.forEach((t, i) => add(t.id, String(i + 1).padStart(2, "0"), t.nav));
}
function markTabs() {
  if (!S.content || !S.state) return;
  for (const t of S.content.tabs) {
    const need = t.steps.filter((s) => s.has_done);
    const ok = need.length && need.every((s) => S.state.done[s.id]);
    $("#tab-" + t.id)?.classList.toggle("done", !!ok);
  }
}
function markSteps() {
  if (!S.state) return;
  document.querySelectorAll(".step[data-id]").forEach((e) => {
    const id = e.dataset.id, derived = e.dataset.derived === "1";
    const d = derived ? S.state.done[id] : S.ran[id];
    e.classList.toggle("done", !!d);
    if (e.gate && S.state.connected) e.gate((S.state.blocked || {})[id] || []);   // a dropped poll keeps the last answer instead of blocking everything
    const l = $(".state span", e); if (l) l.textContent = d ? (derived ? "done" : "ran") : (derived ? "to do" : "");
  });
}
function show(id) {
  S.tab = id; location.hash = id;
  document.querySelectorAll(".tab").forEach((b) => b.setAttribute("aria-selected", b.id === "tab-" + id ? "true" : "false"));
  const main = $("#main"); main.innerHTML = "";
  main.append(id === "intro" ? introPage() : tabPage(S.content.tabs.find((t) => t.id === id)));
  markSteps(); fillChecks(); window.scrollTo({ top: 0 });
  $("#tab-" + id)?.scrollIntoView({ block: "nearest", inline: "center" });
}

/* ─────────────── intro ─────────────── */
const ICON = (n, w) => h("img", { src: `icons/${n}${w ? "_w" : ""}.svg`, alt: "", "aria-hidden": "true" });

function introPage() {
  const tabs = S.content.tabs;
  const page = h("div");
  page.append(h("section", { class: "hero" }, h("div", { class: "wrap" },
    h("div", {},
      h("div", { class: "bar" }),
      h("div", { class: "eyebrow", style: "color:var(--mist)" }, "EDB Postgres AI · CloudNativePG"),
      h("h1", { style: "margin-top:12px" }, "Postgres on Kubernetes,", h("br"), "run like a service"),
      h("p", { class: "lede" }, "A hands-on walk-through. Install the operator, deploy a cluster, add PostGIS and TimescaleDB to it, break it on purpose, back it up to S3 with Barman Cloud " +
        "and Klio, go back in time, and upgrade it without downtime. Every step is a real command you can read, edit and run, " +
        "while the Live cluster panel shows what Kubernetes does about it."),
      h("div", { class: "cta" },
        h("button", { class: "btn gold", onclick: () => show("platform") }, "Start the demo"),
        h("button", { class: "btn ghost-light", onclick: () => document.getElementById("arch").scrollIntoView() }, "See the architecture")),
    ),
    h("div", { class: "hero-art", "aria-hidden": "true" },
      ["platform", "relational", "security", "runtime", "postgresql", "network"].map((n, i) =>
        h("div", { class: "ico" + (i === 4 ? " hi" : "") }, ICON(n, true)))),
  )));

  const wrap = h("div", { class: "wrap" });
  wrap.append(h("section", { class: "block" },
    h("div", { class: "seclabel" }, "What you will do"),
    h("div", { class: "pillars" }, tabs.map((t, i) => h("div", { class: "pillar" },
      h("div", { class: "num" }, String(i + 1).padStart(2, "0")),
      h("h3", {}, t.nav),
      h("p", {}, t.lede.replace(/<[^>]+>/g, "")),
      h("button", { class: "go", onclick: () => show(t.id) }, "Open " + t.nav.toLowerCase()))))));

  wrap.append(h("section", { class: "block", id: "arch" },
    h("div", { class: "seclabel" }, "How it fits together"),
    h("div", { class: "arch", html: ARCH_SVG }),
    h("div", { class: "strip blue" }, h("b", {}, "The idea: "),
      "the database is an object. You describe what you want, the operator makes it so and keeps it so. Backups, failover, upgrades and recovery are further objects, not runbooks.")));

  wrap.append(h("section", { class: "block" },
    h("div", { class: "seclabel" }, "Why this matters"),
    h("div", { class: "facts" }, h("ul", {},
      [["No StatefulSet", "The operator manages pods and volumes itself, so it can promote the right replica and never loses a committed transaction."],
       ["Self-healing", "Kill the primary: a replica is promoted in seconds, the old volume is rebuilt from the new primary."],
       ["Backups to S3", "Continuous WAL archive plus base backups, from a sidecar. No cron jobs, no scripts."]]
        .map(([a, b]) => h("li", { html: `<b>${a}.</b> ${b}` }))),
      h("ul", {},
      [["Time travel", "Restore to any second inside the recoverability window, into a new cluster, without touching production."],
       ["Rolling updates", "Minor updates roll through the replicas first. Major upgrades run in place, from a manifest change."],
       ["Klio", "The next-generation backup server: WAL is streamed, not shipped in 16 MB files, and base backups are deduplicated."]]
        .map(([a, b]) => h("li", { html: `<b>${a}.</b> ${b}` }))))));

  wrap.append(h("section", { class: "block" },
    h("div", { class: "seclabel" }, "This environment"),
    h("div", { class: "checks", id: "checks" }),
    h("div", { style: "margin-top:20px;display:flex;gap:10px;flex-wrap:wrap;align-items:center" },
      h("span", { style: "color:var(--slate);font-size:13px;flex:1;min-width:260px" },
        "The button at the top left, \"Reset the demo\", removes everything the tabs create (clusters, backups, operators, the Klio server, bucket contents) and returns to the freshly provisioned platform. It is off until the demo has created something. About two minutes.")),
    h("p", { class: "footnote", html: "Your own terminal: <code>export KUBECONFIG=\"$PWD/state/kubeconfig\"</code> in the repository folder gives you the same <code>kubectl</code> the steps use." })));

  wrap.append(h("footer", { class: "foot" }, "©EDB 2026 — ALL RIGHTS RESERVED."));
  page.append(wrap);
  return page;
}

function fillChecks() {
  const box = $("#checks"); if (!box) return;
  const st = S.state; box.innerHTML = "";
  const row = (cls, a, b) => box.append(h("div", { class: "check " + cls }, h("span", { class: "dot" }), h("span", {}, h("b", {}, a), " ", h("small", {}, b))));
  if (!st || !st.connected) return row("bad", "kind cluster", "not reachable right now");
  const kinds = (k) => st.nodes.filter((n) => n.kind === k).length;
  row("ok", "kind cluster", `${st.nodes.length} nodes: ${kinds("postgres")} for PostgreSQL, ${kinds("klio")} reserved for Klio (tainted), 1 control plane`);
  const lg = st.logins || {}, who = (l, role) => h("b", { class: "login" }, `${role} ${l[0]}, password ${l[1]}`);   // bold, so the login stands out in the line
  row(st.ops.rustfs ? "ok" : "bad", "S3 object storage (RustFS)", st.ops.rustfs ? ["buckets barman-bucket and klio-bucket, TLS, inside the cluster", ...(lg.s3 && lg.s3[0] ? [" (", who(lg.s3, "user"), ")"] : [])] : "not running");
  row(st.ops.certmanager ? "ok" : "bad", "cert-manager", "issues the certificates for the plugins and for Klio's mutual TLS");
  row(st.ops.cnpg ? "ok" : "warn", "CloudNativePG operator", st.ops.cnpg ? "installed" : "not installed yet: you do that in the Platform tab");
  row(st.ops.barman ? "ok" : "warn", "Barman Cloud plugin", st.ops.barman ? "installed" : "not installed yet: Platform tab");
  row(st.ops.klio ? "ok" : "warn", "Klio operator", st.ops.klio ? "installed" : "not installed yet: you do that in the Klio tab");
  row("ok", "PostgreSQL from your laptop", [`NodePort published on localhost:${st.ports.pg} once the cluster exists`, ...(lg.app ? [" (", who(lg.app, "user"), "; ", who(lg.superuser, "superuser"), ")"] : [])]);
}

/* The reset button lives in the top bar. It is off while there is nothing to reset, and while a reset runs. */
function markReset() {
  const b = $("#reset-btn");
  if (!b || S.resetting) return;
  const r = resetState(S.state);
  b.disabled = !r.enabled; b.title = r.why;
}

/* Open a UI that lives inside the cluster (the RustFS console): the server starts a port-forward bound to 127.0.0.1 and says where it listens. */
async function openForward(name) {
  try {
    const r = await api("/api/forward", { name });
    if (r.error) return toast("Could not open it: " + r.error);
    window.open(r.url, "_blank", "noopener");
    toast(`${r.url} opened. The browser warns about the certificate (the demo's own CA). Login: S3_USER and S3_PASSWORD in config.env.`);
  } catch (e) { toast("Could not open it: " + e); }
}

/* A confirmation that is not one Enter away: the safe button has the focus, and the destructive one says what it does. */
function confirmReset() {
  return new Promise((resolve) => {
    let answered = false;
    const answer = (v) => { answered = true; resolve(v); m.close(); };
    const cancel = h("button", { type: "button", class: "btn", onclick: () => answer(false) }, "Cancel");
    const go = h("button", { type: "button", class: "btn danger", onclick: () => answer(true) }, "Remove everything");
    const m = openModal("Reset the demo?", "this cannot be undone",
      h("p", {}, "This removes every cluster, backup, pooler and the writer, the Barman Cloud plugin, Klio and the CloudNativePG operator, and empties both S3 buckets."),
      h("p", {}, "The platform stays: the kind cluster, the images, cert-manager, RustFS, the Age key and this page. Getting back to where you are now takes several minutes."),
      h("div", { style: "display:flex;gap:10px;justify-content:flex-end;margin-top:18px" }, cancel, go));
    m.onclose = () => { if (!answered) resolve(false); };
    cancel.focus();
  });
}

async function resetDemo() {
  if (S.resetting || !(await confirmReset())) return;
  S.resetting = true;
  const b = $("#reset-btn"); b.disabled = true; b.textContent = "Resetting…";
  let id;
  try { ({ id } = await api("/api/reset", {})); } catch (e) { S.resetting = false; b.textContent = "Reset the demo"; markReset(); return toast("Could not start the reset: " + e); }
  const out = h("pre", { class: "psqlout" }, "");
  const modal = openModal("Reset the demo", "removes clusters, backups, operators and bucket contents. You can close this when it is done", out);
  modal.lock(true);                                      // closing only makes sense once the reset has finished
  let off = 0, text = "";
  try {
    for (;;) {
      const r = await api(`/api/job?id=${id}&from=${off}`); text += r.text; off = r.next;
      out.innerHTML = ansi(text); out.scrollTop = out.scrollHeight;
      if (r.done) { out.append(document.createTextNode(r.rc === 0 ? "\n✔ Reset complete. Start again in the Platform tab." : `\n✘ Reset failed (exit ${r.rc}).`)); out.scrollTop = out.scrollHeight; break; }
      await new Promise((r2) => setTimeout(r2, 500));
    }
  } catch (e) { out.append(document.createTextNode("\n[lost contact with the demo server] " + e)); }
  finally { modal.lock(false); }
  S.resetting = false; b.textContent = "Reset the demo"; S.ran = {};
  await refresh({ fresh: true }); markReset();
}

const ARCH_SVG = (() => {
  const C = "#28495a", SL = "#567f8d", MI = "#a8c2ca", FR = "#e8f2f5", GO = "#e7c568", GOD = "#b8921f", GR = "#05825f", TE = "#1d9a9a", BL = "#2f7fd0", WA = "#fbf3e1";
  const mk = (c) => `<marker id="ia-${c.slice(1)}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`;
  const ar = (d, c, flow, w = 1.8, dash) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" ${flow ? 'class="gflow"' : dash ? `stroke-dasharray="${dash}"` : ""} marker-end="url(#ia-${c.slice(1)})"/>`;
  const pill = (x, l, on) => `<rect x="${x}" y="12" width="124" height="24" rx="12" fill="#fff" stroke="${C}" stroke-width="1.4"/><text x="${x + 62}" y="28" text-anchor="middle" font-size="11.5" fill="${C}">${l}</text>`;
  const pod = (x, y, w, h, name, tag, l1, l2, dark) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="9" fill="${dark ? C : FR}" stroke="${dark ? C : MI}" stroke-width="1.6"/>
    <circle cx="${x + 14}" cy="${y + 16}" r="5" fill="${GR}"/><text x="${x + 26}" y="${y + 20}" font-size="13" font-weight="700" fill="${dark ? "#fff" : C}">${name}</text>
    <text x="${x + 12}" y="${y + 42}" font-size="10" font-weight="700" letter-spacing=".1em" fill="${dark ? GO : SL}">${tag}</text>
    <text x="${x + 12}" y="${y + 62}" font-size="12" fill="${dark ? "#cfe0e6" : SL}">${l1}</text>${l2 ? `<text x="${x + 12}" y="${y + 78}" font-size="12" fill="${dark ? "#cfe0e6" : SL}">${l2}</text>` : ""}
    <g transform="translate(${x + 12},${y + h - 20})"><rect width="11" height="8" rx="2" fill="none" stroke="${dark ? "#cfe0e6" : SL}" stroke-width="1.1"/><text x="16" y="7.5" font-size="9.5" fill="${dark ? "#cfe0e6" : SL}">PVC data + WAL</text></g>`;
  const cyl = (x, y, w, t1, t2) => `<path d="M${x} ${y + 12} v56 a${w / 2} 12 0 0 0 ${w} 0 v-56" fill="#fff" stroke="${C}" stroke-width="1.6"/><ellipse cx="${x + w / 2}" cy="${y + 12}" rx="${w / 2}" ry="12" fill="${FR}" stroke="${C}" stroke-width="1.6"/>
    <text x="${x + w / 2}" y="${y + 44}" text-anchor="middle" font-size="12" font-weight="700" fill="${C}">${t1}</text><text x="${x + w / 2}" y="${y + 60}" text-anchor="middle" font-size="10.5" fill="${SL}">${t2}</text>`;
  return `<svg viewBox="0 0 980 420" role="img" aria-label="Architecture: the operator manages a three-instance cluster with a primary and two replicas on three nodes. WAL and backups go to S3 through the Barman Cloud plugin. A Klio-protected cluster streams WAL to the Klio server on a reserved node, which copies to S3 as tier 2.">
  <defs>${[C, SL, GOD, GR, TE, BL].map(mk).join("")}</defs>
  <text x="14" y="28" font-size="11" font-weight="700" letter-spacing=".12em" fill="${SL}">KIND · ONE CLUSTER, FIVE NODES</text>
  ${pill(330, "pg-main-rw")}${pill(480, "pg-main-ro")}${pill(630, "pg-main-r")}
  <rect x="14" y="120" width="150" height="92" rx="9" fill="#fff" stroke="${C}" stroke-width="1.6"/><text x="26" y="142" font-size="10" font-weight="700" letter-spacing=".1em" fill="${SL}">OPERATOR</text>
  <text x="26" y="164" font-size="13" font-weight="700" fill="${C}">CloudNativePG</text><text x="26" y="182" font-size="11.5" fill="${SL}">watches every Cluster</text><circle cx="146" cy="138" r="5" fill="${GR}"/>
  <rect x="14" y="228" width="150" height="76" rx="9" fill="#fff" stroke="${SL}" stroke-width="1.4"/><text x="26" y="248" font-size="10" font-weight="700" letter-spacing=".1em" fill="${SL}">PLUGINS</text>
  <text x="26" y="268" font-size="12" font-weight="500" fill="${C}">barman-cloud</text><text x="26" y="286" font-size="12" font-weight="500" fill="${C}">klio</text>
  ${ar("M164 166 L196 166", SL, false, 1.4, "4 4")}
  <rect x="198" y="58" width="552" height="330" rx="12" fill="none" stroke="${MI}" stroke-dasharray="6 5"/>
  <text x="212" y="78" font-size="10" font-weight="700" letter-spacing=".12em" fill="${SL}">CLUSTER PG-MAIN · 3 NODES</text><text x="736" y="78" text-anchor="end" font-size="11" font-weight="500" fill="${GR}">Cluster in healthy state</text>
  ${ar("M392 36 L292 118", C, false, 1.8)}${ar("M542 36 L472 118", SL, false, 1.3)}${ar("M542 36 L652 118", SL, false, 1.3)}
  ${pod(212, 120, 160, 112, "pg-main-1", "PRIMARY", "PostgreSQL 16", "node 1", true)}${pod(392, 120, 160, 112, "pg-main-2", "REPLICA", "PostgreSQL 16", "node 2", false)}${pod(572, 120, 160, 112, "pg-main-3", "REPLICA", "PostgreSQL 16", "node 3", false)}
  ${ar("M300 232 Q342 264 398 234", BL, true, 2.4)}${ar("M290 232 Q430 290 580 234", BL, true, 2.4)}
  ${pod(572, 282, 160, 98, "pg-klio-1", "KLIO-PROTECTED", "PostgreSQL 17", "", true)}
  ${ar("M236 232 L236 262 L774 262 L774 112 L808 112", GOD, true, 2)}
  <text x="250" y="282" font-size="10" fill="${GOD}">WAL + base backups (Barman Cloud)</text>
  ${cyl(810, 70, 150, "S3 object store", "barman-bucket")}
  <text x="885" y="168" text-anchor="middle" font-size="10" font-weight="700" letter-spacing=".08em" fill="${SL}">WAL ARCHIVE ✓</text>
  ${ar("M732 330 L806 306", TE, true, 2.2)}<text x="738" y="352" font-size="10" fill="${TE}">WAL stream</text>
  <rect x="808" y="236" width="156" height="74" rx="9" fill="${WA}" stroke="${GO}" stroke-width="1.6"/><text x="820" y="256" font-size="10" font-weight="700" letter-spacing=".1em" fill="${SL}">KLIO SERVER</text>
  <text x="820" y="275" font-size="12" font-weight="700" fill="${C}">tier 1 on PVCs</text><text x="820" y="292" font-size="10.5" fill="${SL}">reserved, tainted node</text>
  ${ar("M886 310 L886 328", TE, true, 2)}
  ${cyl(820, 332, 132, "Tier 2 · S3", "klio-bucket").replace(/y="(\d+)"/g, (m, y) => m)}
  </svg>`;
})();

/* ─────────────── modal ─────────────── */
function openModal(title, sub, ...body) {
  let locked = false;                                   // lock(true): ignore Escape, the backdrop and the x until lock(false)
  const tryClose = () => { if (!locked) close(); };
  let pinned = false;                                   // pin(true): Escape and the backdrop no longer close (a terminal needs Esc)
  const x = h("button", { class: "modal-x", "aria-label": "Close", onclick: tryClose }, "×");
  const modal = h("div", { class: "modal-back", onmousedown: (e) => { if (e.target === modal && !pinned) tryClose(); } },
    h("div", { class: "modal", role: "dialog", "aria-modal": "true" },
      h("div", { class: "modal-head" }, h("h2", {}, title), h("span", { class: "modal-sub" }, sub), x),
      h("div", { class: "modal-body" }, body)));
  const onkey = (e) => { if (e.key === "Escape" && !pinned) tryClose(); };
  const box = modal.querySelector(".modal"), head = modal.querySelector(".modal-head");
  let geomKey = "", cleanup = null;
  const api2 = { close, lock, el: modal, pin: (v) => { pinned = v; }, onclose: null, minimizable, floating };
  function close() {
    if (geomKey && !modal.classList.contains("min")) S.geom[geomKey] = { l: box.offsetLeft, t: box.offsetTop, w: box.offsetWidth, h: box.offsetHeight };
    if (cleanup) cleanup();
    if (api2.onclose) api2.onclose(); modal.remove(); document.removeEventListener("keydown", onkey); document.body.classList.remove("modal-open"); }
  /* a minimize button for the consoles: the modal shrinks to a bar at the bottom right and everything inside, a running shell included, keeps living */
  function minimizable() {
    const b = h("button", { class: "modal-x modal-min", type: "button", "aria-label": "Minimize", title: "Minimize: the console keeps running" }, "–");
    b.onclick = () => { const on = modal.classList.toggle("min"); b.textContent = on ? "▢" : "–"; b.title = on ? "Restore" : "Minimize: the console keeps running"; if (!modal.classList.contains("float")) document.body.classList.toggle("modal-open", !on); if (!on) window.dispatchEvent(new Event("resize")); };
    x.before(b);
  }
  /* a floating window instead of a dialog: no backdrop (the page behind stays usable), moved by its title bar, resized by the corner (CSS `resize`),
     brought to the front by a click, and opened again where and as big as it was left */
  S.z = S.z || 60;
  function floating(key, w, hgt) {
    geomKey = key; S.geom = S.geom || {};
    const g = S.geom[key], vw = innerWidth, vh = innerHeight;
    const W = Math.min(g ? g.w : w, vw - 20), H = Math.min(g ? g.h : hgt, vh - 20);
    modal.classList.add("float"); document.body.classList.remove("modal-open");
    modal.style.zIndex = String(++S.z);                      // a window that opens is in front
    const keep = () => {                                  // never lose the title bar: some of it must stay on screen
      box.style.left = Math.min(Math.max(box.offsetLeft, 120 - box.offsetWidth), innerWidth - 120) + "px";
      box.style.top = Math.min(Math.max(box.offsetTop, 0), innerHeight - 40) + "px";
    };
    Object.assign(box.style, { width: W + "px", height: H + "px", left: (g ? g.l : Math.max(10, (vw - W) / 2)) + "px", top: (g ? g.t : Math.max(10, Math.min(90, vh - H - 10))) + "px" });
    keep(); window.addEventListener("resize", keep);
    cleanup = () => window.removeEventListener("resize", keep);
    box.addEventListener("pointerdown", () => { modal.style.zIndex = String(++S.z); }, true);   // a click brings this window in front of the other console
    head.addEventListener("pointerdown", (e) => {
      if (e.target.closest("button, input, select") || modal.classList.contains("min") || e.button !== 0) return;
      const dx = e.clientX - box.offsetLeft, dy = e.clientY - box.offsetTop;
      head.setPointerCapture(e.pointerId);
      const mv = (ev) => { box.style.left = (ev.clientX - dx) + "px"; box.style.top = (ev.clientY - dy) + "px"; keep(); };
      const up = () => { head.removeEventListener("pointermove", mv); head.removeEventListener("pointerup", up); head.removeEventListener("pointercancel", up); };
      head.addEventListener("pointermove", mv); head.addEventListener("pointerup", up); head.addEventListener("pointercancel", up);
    });
  }
  function lock(on) { locked = on; x.disabled = on; x.title = on ? "available when the reset is complete" : ""; }
  document.addEventListener("keydown", onkey); document.body.classList.add("modal-open"); document.body.append(modal);
  return api2;
}

/* ─────────────── SQL console ─────────────── */
const CONSOLE_DEFAULT = `-- Any SQL (and psql meta-commands such as \\dt) against a live instance
select version();
select pg_is_in_recovery() as is_replica, pg_postmaster_start_time() as started;
\\dt`;

async function openSqlConsole() {
  if ($("#sql-modal")) return;
  S.sql = S.sql || { text: CONSOLE_DEFAULT, db: "app", target: "", out: "", err: false, ms: null };
  const targets = await api("/api/console").catch(() => []);
  const opts = [];
  for (const t of targets) {
    for (const p of t.pods) opts.push({ v: `${t.ns}|${p.name}`, label: `${t.cluster} · ${p.name} (${p.role === "primary" ? "primary, read-write" : "replica, read-only"})`, primary: p.role === "primary" });
  }
  opts.sort((a, b) => (b.primary - a.primary) || a.label.localeCompare(b.label));
  const sel = h("select", { "aria-label": "run on" }, opts.length ? opts.map((o) => h("option", { value: o.v, selected: o.v === S.sql.target }, o.label)) : h("option", { value: "" }, "no cluster is running yet"));
  const db = h("input", { type: "text", value: S.sql.db, size: 8, "aria-label": "database", list: "dbs", style: "background:var(--abyss);color:#fff;border:1px solid var(--slate);border-radius:6px;padding:3px 6px;font:500 12px var(--mono)" });
  const ta = h("textarea", { class: "cmd", spellcheck: "false", rows: 8 }); ta.value = S.sql.text;
  const out = h("pre", { class: "psqlout" }); const meta = h("div", { class: "res-meta" }); const cmdl = h("div", { class: "cmdline" });
  const draw = () => {
    out.style.display = S.sql.out ? "" : "none"; out.textContent = S.sql.out; out.classList.toggle("err", !!S.sql.err);
    meta.textContent = S.sql.ms != null ? `${S.sql.ms} ms` : "";
    const [ns, pod] = (sel.value || "").split("|");
    cmdl.textContent = pod ? `kubectl exec -i -n ${ns} ${pod} -c postgres -- psql -U postgres -d ${db.value}` : "";
  };
  sel.addEventListener("change", () => { S.sql.target = sel.value; draw(); }); db.addEventListener("input", () => { S.sql.db = db.value; draw(); });
  const run = h("button", { class: "mini run" }, "Run");
  const go = async () => {
    const [ns, pod] = (sel.value || "").split("|");
    if (!pod) return toast("Deploy a cluster first (Cluster tab).");
    if (!ta.value.trim() || run.disabled) return;
    run.disabled = true; run.textContent = "Running…"; S.sql.text = ta.value;
    const r = await api("/api/psql", { ns, pod, db: db.value || "app", sql: ta.value }).catch((e) => ({ ok: false, out: String(e) }));
    run.disabled = false; run.textContent = "Run";
    Object.assign(S.sql, { out: r.out, err: !r.ok, ms: r.ms }); draw();
  };
  run.addEventListener("click", go);
  ta.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); go(); } });
  ta.addEventListener("input", () => { S.sql.text = ta.value; });
  const clear = h("button", { class: "mini", onclick: () => { ta.value = ""; S.sql.text = ""; S.sql.out = ""; draw(); ta.focus(); } }, "Clear");
  const m = openModal("SQL Console", "psql on a live instance · Ctrl+Enter runs · replicas are read-only",
    h("datalist", { id: "dbs" }, h("option", { value: "app" }), h("option", { value: "postgres" })),
    h("div", { class: "sqlbox", id: "sql-modal" },
      h("div", { class: "sqlbar" }, h("span", {}, "SQL"), h("span", { class: "grow" }), h("span", { class: "sel" }, "on", sel), h("span", { class: "sel" }, "db", db), clear, run), ta),
    meta, out, cmdl);
  m.minimizable(); m.floating("sql", 900, Math.min(640, Math.round(innerHeight * 0.8)));
  draw(); ta.focus();
}

/* ─────────────── Shell console: the user's own shell (bash, zsh, fish...) on a pty, drawn by xterm.js ─────────────── */
const b64enc = (str) => { const u = new TextEncoder().encode(str); let s = ""; for (const c of u) s += String.fromCharCode(c); return btoa(s); };
const b64dec = (b) => Uint8Array.from(atob(b), (c) => c.charCodeAt(0));

function openShellConsole() {
  if ($("#shell-modal")) return;
  const holder = h("div", { class: "termbox", id: "shell-modal" });
  const m = openModal("Shell Console", "your default shell on this machine · type exit to close", holder); m.minimizable(); m.floating("shell", 1000, Math.round(innerHeight * 0.62));
  m.el.querySelector(".modal").classList.add("termmodal");
  const term = new Terminal({ cursorBlink: true, fontSize: 13, fontFamily: "'JetBrains Mono', ui-monospace, Menlo, monospace", scrollback: 5000,
    theme: { background: "#0a171d", foreground: "#cfe0e6", cursor: "#e7c568" } });
  const fit = new FitAddon.FitAddon(); term.loadAddon(fit); term.open(holder);
  let id = 0, alive = true, off = 0, sendQ = "", sending = false, rz = 0;
  m.pin(true);
  m.onclose = () => { alive = false; ro.disconnect(); if (id) api("/api/term/close", { id }).catch(() => {}); term.dispose(); };
  const closeAll = () => m.close();
  const flush = async () => {                       // keystrokes are batched so typing stays ordered and cheap
    if (sending || !id) return; sending = true;
    while (sendQ) { const d = sendQ; sendQ = ""; await api("/api/term/input", { id, data: b64enc(d) }).catch(() => {}); }
    sending = false;
  };
  term.onData((d) => { sendQ += d; flush(); });
  const doFit = () => { try { fit.fit(); } catch { return; } clearTimeout(rz); rz = setTimeout(() => id && api("/api/term/resize", { id, cols: term.cols, rows: term.rows }).catch(() => {}), 100); };
  const ro = new ResizeObserver(doFit); ro.observe(holder);
  (async () => {
    fit.fit();
    const o = await api("/api/term/open", { cols: term.cols, rows: term.rows }).catch(() => ({}));
    if (!o.id) { term.write("Could not start a shell: the server has no terminal support.\r\nRestart the demo server (app/server.py) and reload this page."); return; }
    id = o.id; flush(); term.focus();
    if (o.shell) m.el.querySelector(".modal-sub").textContent = `interactive ${o.shell}, your default shell on this machine · type exit to close`;
    while (alive) {
      let r;
      try { r = await api(`/api/term/read?id=${id}&from=${off}`); } catch { await new Promise((x) => setTimeout(x, 800)); continue; }
      if (r.error) { term.write("\r\n[session lost]"); break; }
      if (r.data) term.write(b64dec(r.data));
      off = r.next;
      if (r.done) { term.write(`\r\n\x1b[2m[shell exited ${r.rc}]\x1b[0m`); setTimeout(() => alive && closeAll(), 700); break; }
    }
  })();
}

/* ─────────────── tab page ─────────────── */
function tabPage(t) {
  const page = h("div");
  page.append(h("div", { class: "wrap" },
    h("div", { class: "masthead" }, h("div", { class: "bar" }),
      h("div", {}, h("div", { class: "eyebrow" }, t.eyebrow), h("h1", {}, t.title), h("p", { class: "lede", html: t.lede })),
      t.deploy ? deployPanel(t) : null),
    h("p", { class: "dotlegend cmdlegend" }, h("span", { class: "cl cl-ctl" }, "bold"), " changes the cluster or the data.   ", h("span", { class: "cl cl-chk" }, "blue"), " shows the consequence: the way to check and learn.   ", h("span", { class: "cl cl-plb" }, "grey"), " is plumbing. Click a command to edit it."),
    h("p", { class: "dotlegend" }, h("i", { class: "d done" }), " done: the cluster confirms it, and it survives a reload.   ", h("i", { class: "d ran" }), " ran: you ran it in this page; nothing in the cluster proves it, and it is forgotten on reload."),
    h("div", { class: "concepts" }, t.concepts.map((c) => h("div", { class: "concept" }, h("h4", {}, c.h), h("p", { html: c.p })))),
    t.steps.map((s) => stepCard(s)),
    h("div", { class: "docs" }, "Docs: ", t.docs.map(([n, u]) => h("a", { href: u, target: "_blank", rel: "noopener" }, n))),
    h("footer", { class: "foot" }, "©EDB 2026 — ALL RIGHTS RESERVED.")));
  return page;
}

/* "Deploy the full platform": the shortcut for starting the demo at tab 2. It runs the listed steps of this tab one after the other, each in its own
   card (command, output and state as if you had clicked Run), skips what the cluster already has, and stops at the first step that fails. */
function deployPanel(t) {
  const ids = t.deploy, title = (id) => t.steps.find((s) => s.id === id).title;
  const status = h("span", { class: "deploy-status", role: "status", "aria-live": "polite" }, "");
  const btn = h("button", { type: "button", class: "btn gold", id: "deploy-btn", disabled: S.deploying ? "" : null,
    title: `Runs steps ${ids.join(", ")} in order: the kubectl plugin, the operator, the Barman Cloud plugin, the image catalog and the ObjectStore. Steps that are already done are skipped. Starting at tab 2? Press this first.` }, "Deploy the full platform");
  btn.addEventListener("click", async () => {
    if (S.deploying || S.running) return toast(S.deploying ? "The platform is already being deployed." : "Wait for the running step to finish first.");
    S.deploying = true; btn.disabled = true;
    const done = (id) => { const c = document.querySelector(`.step[data-id="${id}"]`); return !!c && !!(c.dataset.derived === "1" ? S.state.done[id] : S.ran[id]); };
    let failed = "", todo = 0;
    try {
      for (const [i, id] of ids.entries()) {
        const card = S.tab === t.id ? document.querySelector(`.step[data-id="${id}"]`) : null;
        if (!card) { failed = "you left the Platform tab"; break; }
        if (done(id)) continue;
        todo++;
        status.className = "deploy-status"; status.textContent = `Step ${id} (${i + 1} of ${ids.length}): ${title(id)}…`;
        card.scrollIntoView({ block: "center", behavior: "smooth" });
        const r = await card.runStep();
        if (!r.ok) { failed = `step ${id} stopped it: ${r.why}`; break; }
      }
    } finally { S.deploying = false; btn.disabled = false; }
    status.className = "deploy-status " + (failed ? "bad" : "ok");
    status.textContent = failed ? `✘ Not finished: ${failed}.` : todo ? "✔ The platform is deployed. Continue in the Cluster tab." : "✔ The platform was already deployed. Continue in the Cluster tab.";
  });
  return h("div", { class: "deploy" }, btn, status);
}

function stepCard(s) {
  const ta = h("textarea", { class: "cmd", spellcheck: "false", rows: Math.min(34, Math.max(2, s.cmd.split("\n").length + 1)), "aria-label": "command" });
  ta.value = s.cmd;
  const result = h("div", { class: "result", "aria-live": "polite" });
  const run = h("button", { class: "mini run" }, "Run");
  const stop = h("button", { class: "mini stop", style: "display:none" }, "Stop");
  // the command is shown colored (control commands bold, checks blue, plumbing grey); a click or the keyboard switches to the plain editable box, leaving it colors again
  const view = h("pre", { class: "cmdview", tabindex: "0", title: "click to edit the command" });
  const wrap = h("div", { class: "cmdwrap" }, view, ta);
  const showView = () => { view.innerHTML = highlightCmd(ta.value); wrap.classList.remove("editing"); };
  const edit = () => { wrap.classList.add("editing"); ta.focus(); };
  view.addEventListener("click", edit); view.addEventListener("focus", edit); ta.addEventListener("blur", showView);
  showView();
  const reset = h("button", { class: "mini", title: "restore the original command", onclick: () => { ta.value = s.cmd; showView(); } }, "Reset");
  let jobId = 0, card, stopped = false;
  // a missing prerequisite is told by the Run button alone: greyed out, and the reasons on hover
  const gate = (list) => {
    const text = list.map((r) => r.msg.replace(/<[^>]+>/g, "") + (r.step ? ` (step ${r.step})` : "")).join("; ");
    run.classList.toggle("blocked", list.length > 0);
    run.setAttribute("aria-disabled", String(list.length > 0));
    run.title = list.length ? "Can't run yet: " + text : "";
  };

  // Run the step and say how it went: {ok, why}. The Run button calls it, and so does "Deploy the full platform".
  const runStep = async () => {
    if (run.disabled) return { ok: false, why: "it is already running" };
    if (run.classList.contains("blocked")) { toast(run.title || "This step cannot run yet."); return { ok: false, why: run.title || "it cannot run yet" }; }
    run.disabled = true; stop.style.display = ""; card.classList.add("running");
    result.innerHTML = "";
    const bar = h("div", { class: "outbar" }, h("span", { class: "run" }, "running"), h("span", { class: "grow" }), h("span", { class: "t" }, "0s"));
    const out = h("pre", { class: "out" }, "");
    result.append(bar, out);
    const t0 = performance.now();
    const tick = setInterval(() => { bar.querySelector(".t").textContent = Math.round((performance.now() - t0) / 1000) + "s"; }, 500);
    let r = { rc: 1, text: "" };
    stopped = false; S.running++;
    // one run of the command; with `keep`, the previous output stays on screen until the new one is complete (a refresh must not flicker)
    const execOnce = async (keep) => {
      ({ id: jobId } = await api("/api/run", { cmd: ta.value, step: s.id }));
      let off = 0, text = "";
      for (;;) {
        const x = await api(`/api/job?id=${jobId}&from=${off}`); r = x;
        text += x.text; off = x.next;
        if (x.text && !keep) {
          const stick = out.scrollTop + out.clientHeight >= out.scrollHeight - 30;
          out.innerHTML = ansi(text); if (stick) out.scrollTop = out.scrollHeight;
        }
        if (x.done) break;
        await new Promise((y) => setTimeout(y, 350));
      }
      if (keep) { const top = out.scrollTop; out.innerHTML = ansi(text); out.scrollTop = top; }
    };
    try {
      if (!s.watch) await execOnce(false);
      else {
        // "watch": repeat the command every `every` seconds until the cluster is stable, then once more so the output shows the final state
        let n = 0, settled = false;
        for (;;) {
          n++; bar.querySelector(".run").textContent = `watching · refresh ${n}`;
          await execOnce(n > 1);
          if (settled || stopped || r.rc !== 0) break;
          await refresh({ fresh: true });
          const c = (S.state.clusters || []).find((x) => x.name === s.watch.cluster);
          if (!c) break;                                              // the cluster was removed: nothing left to wait for
          if (c.phase.startsWith("Cluster in healthy state") && c.ready === c.instances) { settled = true; continue; }
          await new Promise((y) => setTimeout(y, (s.watch.every || 1) * 1000));
          if (stopped) break;
        }
      }
    } catch (e) { out.textContent += "\n[request failed] " + e; r.rc = 1; } finally { S.running--; }
    clearInterval(tick);
    bar.innerHTML = ""; const okk = r.rc === 0 || (stopped && !!s.watch);
    bar.append(h("span", { class: okk ? "ok" : "bad" }, okk ? "✔ finished" : `✘ exit ${r.rc}`), h("span", { class: "grow" }), h("span", {}, `${s.watch ? Math.round((performance.now() - t0) / 1000) : r.secs}s`));
    if (okk) S.ran[s.id] = true;
    run.disabled = false; stop.style.display = "none"; card.classList.remove("running");
    markSteps(); await refresh({ fresh: true });          // gate and draw from a snapshot taken after the step, not from the one held before it
    return { ok: okk, why: okk ? "" : `it failed (exit ${r.rc}), see its output` };
  };
  run.addEventListener("click", () => { runStep(); });
  stop.addEventListener("click", () => { stopped = true; if (jobId) api("/api/cancel", { id: jobId }); });

  const body = h("div", { class: "step-body" },
    h("p", { class: "why", html: s.why }),
    h("div", { class: "sqlbox" },
      h("div", { class: "sqlbar" }, h("span", {}, "Command"), h("span", { class: "grow" }), reset, stop, run), wrap),
    result,
    s.note ? h("p", { class: "note", html: s.note }) : null);

  card = h("div", { class: "step" + (s.danger ? " danger" : ""), "data-id": s.id, "data-derived": s.has_done ? "1" : "0" },
    h("div", { class: "step-head" }, h("span", { class: "num" }, s.id), h("div", { class: "ttl" }, h("h3", {}, s.title), s.what ? h("div", { class: "what" }, s.what) : null),
      h("span", { class: "state" }, h("i"), h("span", {}, s.has_done ? "to do" : ""))),
    body);
  card.gate = gate; card.runStep = runStep;
  return card;
}

boot();
