/* Live cluster panel: one graph per PostgreSQL cluster (services, pods, replication, WAL archive, backups, Klio),
   redrawn from /api/state every ~1.2 s. Pods are keyed SVG groups that slide and fade, arrows are only replaced when they change,
   so CSS animations never restart. */
const Live = (() => {
  const COAL = "#28495a", SLATE = "#567f8d", MIST = "#a8c2ca", FROST = "#e8f2f5", GOLD = "#e7c568", CORAL = "#e96f4c", GREEN = "#05825f", TEAL = "#1d9a9a", BLUE = "#2f7fd0", WARM = "#fbf3e1", PINK = "#fbeeea";
  const NS = "http://www.w3.org/2000/svg", W = 760, BAND = 372;
  let chip, evs, root, head, ctrl, ctrlPods, svg, bks, legend, gStatic, gArrows, gPods;
  const prev = { role: {}, lsn: {}, busy: {}, sig: {} }, pods = {}, podEls = new Map();
  let state = null;

  const svgEl = (tag, attrs = {}) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };

  function mount(el) {
    root = el;
    head = h("div", { class: "lhead" }, h("span", { class: "dot" }), h("span", {}, "Live cluster graph"), chip = h("span", { class: "hchip" }), h("span", { class: "grow" }),
      h("button", { type: "button", id: "live-refresh", title: "ask the server for a fresh snapshot now", onclick: () => refresh({ fresh: true }) }, "Refresh"),
      h("button", { type: "button", id: "live-full", onclick: toggleFull }, "Expand"));
    ctrlPods = h("div", { style: "display:contents" });
    ctrlPods.addEventListener("click", (ev) => { const b = ev.target.closest && ev.target.closest("[data-open]"); if (b) openForward(b.dataset.open); });
    ctrl = h("div", { class: "ctrl" }, h("span", { class: "nl" }, "Platform"), ctrlPods);
    svg = svgEl("svg", { viewBox: `0 0 ${W} ${BAND}`, class: "graph", role: "img", "aria-label": "Live graph of the PostgreSQL clusters" });
    const d = svgEl("defs");
    d.innerHTML = [COAL, SLATE, GOLD, CORAL, GREEN, TEAL, BLUE, "#b8921f"].map((c) => `<marker id="ah-${c.slice(1)}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`).join("");
    svg.append(d);
    gStatic = svgEl("g"); gArrows = svgEl("g"); gPods = svgEl("g");
    svg.append(gStatic, gArrows, gPods);
    bks = h("div", { class: "bks" });
    legend = h("div", { class: "legendrow", html:
      `<span><i style="border-color:${BLUE}"></i>replication</span><span><i style="border-color:#b8921f"></i>WAL archive</span>` +
      `<span><i style="border-color:${CORAL}"></i>base backup</span><span><i style="border-color:${TEAL}"></i>Klio stream / tier 2</span>` +
      `<span><i style="border-color:${GREEN}"></i>application writes</span>` +
      `<span class="lnote">gold arrow: WAL archived per segment (Barman). Teal arrow: WAL streamed continuously (Klio).</span>` });
    evs = h("div", { class: "evs" });
    root.append(head, h("div", { class: "lbody" }, ctrl, svg, h("div", { class: "lsec" }, "Backups"), bks, legend, h("div", { class: "lsec" }, "Kubernetes events"), evs));
    setInterval(paintAge, 1000);
  }

  /* The header dot says how old the data on screen is, so a page that stopped following the cluster looks different from one that is current:
     green up to 3 s, amber (stale) up to 10 s, red (old) after that. The tooltip gives the age. */
  const STALE_SECS = 3, OLD_SECS = 10;
  function paintAge() {
    if (!head || !state || !state.t) return;
    const age = Math.max(0, Date.now() / 1000 - state.t);
    head.classList.toggle("stale", age > STALE_SECS && age <= OLD_SECS);
    head.classList.toggle("old", age > OLD_SECS);
    head.title = `snapshot ${Math.round(age)} s old`;
  }

  /* "3/3 instances ready, primary pg-main-1": the state of the main cluster in one line, for the header */
  function headline(st) {
    const c = (st.clusters || [])[0];
    if (!c) return "";
    const prim = (st.pods || []).find((p) => p.kind === "pg" && p.cluster === c.name && p.role === "primary" && !p.deleting);
    return `${c.ready}/${c.instances} instances ready` + (prim ? ` · primary ${prim.name}` : " · no primary");
  }

  function toggleFull() {
    const full = root.classList.toggle("full");
    document.body.classList.toggle("live-full", full);
    $("#live-full").textContent = full ? "Close" : "Expand";
  }

  /* ── building blocks ── */
  const arrow = (d, color, flow, w = 1.8, dash) =>
    `<path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" ${flow ? 'class="gflow"' : dash ? `stroke-dasharray="${dash}"` : ""} marker-end="url(#ah-${color.slice(1)})"/>`;
  const pill = (x, y, w, label, active, color = COAL) =>
    `<rect x="${x}" y="${y}" width="${w}" height="24" rx="12" fill="${active ? "#fff" : FROST}" stroke="${active ? color : MIST}" stroke-width="1.4"/>` +
    `<text x="${x + w / 2}" y="${y + 16}" text-anchor="middle" font-size="11" font-weight="500" fill="${active ? color : SLATE}">${esc(label)}</text>`;
  const cylinder = (x, y, w, fill, stroke, dash) =>
    `<path d="M${x} ${y + 11} v54 a${w / 2} 11 0 0 0 ${w} 0 v-54" fill="${fill}" stroke="${stroke}" stroke-width="1.6" ${dash ? 'stroke-dasharray="5 4"' : ""}/>` +
    `<ellipse cx="${x + w / 2}" cy="${y + 11}" rx="${w / 2}" ry="11" fill="${dash ? "#fff" : FROST}" stroke="${stroke}" stroke-width="1.6"/>`;

  /* The word a platform chip carries next to its name; "" when the pod is healthy. Pure: a state in, a word out. */
  function statusWord(p, now = Date.now()) {
    if (p.deleting) return "terminating";
    if (p.ready) return "";
    const st = p.status || "", n = p.restarts || 0;
    if (/CrashLoop|Error/.test(st) || n >= 3) return "crash looping" + (n ? ` ${n}x` : "");
    if (/ImagePull/.test(st)) return "image pull failing";
    const age = p.created ? now - new Date(p.created).getTime() : 0;
    return /Pending|ContainerCreating|PodInitializing/.test(st) || age < 30000 ? "starting" : "not ready";
  }
  /* the bucket the ObjectStore really points at; the old default only while no ObjectStore exists */
  const bucketOf = (st) => ((st.stores || [])[0] || {}).bucket || "barman-bucket";
  const isFenced = (c, p) => c && (c.fenced.includes("*") || c.fenced.includes(p.name));
  function podStyle(p, c) {
    if (p.kind === "job") return { fill: WARM, stroke: GOLD, tx: COAL, dash: "5 4", tag: "JOB · " + (p.job || "").toUpperCase() };
    if (p.deleting) return { fill: PINK, stroke: CORAL, tx: COAL, dash: "4 3", tag: "TERMINATING", op: 0.6 };
    if (isFenced(c, p)) return { fill: PINK, stroke: CORAL, tx: COAL, dash: "6 3", tag: "FENCED" };
    if (!p.ready) return { fill: WARM, stroke: GOLD, tx: COAL, dash: "5 4", tag: p.status === "Pending" ? "PENDING" : "STARTING", blink: true };
    if (p.role === "primary") return { fill: COAL, stroke: COAL, tx: "#fff", tag: "PRIMARY", sub: "#cfe0e6" };
    return { fill: FROST, stroke: MIST, tx: COAL, tag: "REPLICA" };
  }

  function podHtml(p, c, w, ht) {
    const s = podStyle(p, c), sub = s.sub || SLATE, lines = [];
    if (p.kind === "job") lines.push(p.phase === "Succeeded" ? "completed" : p.status || p.phase);
    else {
      lines.push(`PostgreSQL ${p.image}`);
      const r = c && p.role === "replica" ? (c.repl || []).find((x) => x.app === p.name) : null;
      if (p.ready && r) lines.push(`${r.sync || "async"} · lag ${r.lag >= 1048576 ? (r.lag / 1048576).toFixed(1) + " MiB" : r.lag >= 1024 ? Math.round(r.lag / 1024) + " KiB" : r.lag > 0 ? (r.lag | 0) + " B" : r.rlag ? r.rlag + " ms" : "0 B"}`);
      else if (p.ready && p.role === "primary" && c && c.wal) lines.push(`LSN ${c.wal}`);
      else if (!p.ready) lines.push(p.deleting ? "shutting down" : p.status || "starting");
      // backends and restarts share one line: a fourth line would run into the PVC row at the bottom of the box
      const extra = [];
      if (p.ready && p.role === "primary" && c && c.conns != null) extra.push(`${c.conns} backend${c.conns === 1 ? "" : "s"}`);
      if (p.restarts) extra.push(`${p.restarts} restart${p.restarts > 1 ? "s" : ""}`);
      if (extra.length) lines.push(extra.join(" · "));
    }
    const dot = p.ready ? GREEN : p.deleting || s.stroke === CORAL ? CORAL : GOLD;
    const node = (p.node || "").replace("cnpg-demo-", "") || "unscheduled";
    const title = p.kind === "job" ? p.name.replace(/-[a-z0-9]{5}$/, "") : p.name;
    return `<rect class="bg" width="${w}" height="${ht}" rx="9" fill="${s.fill}" stroke="${s.stroke}" stroke-width="1.6" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""} ${s.op ? `opacity="${s.op}"` : ""}/>
      <circle cx="14" cy="16" r="5" fill="${dot}" class="${s.blink ? "blink" : ""}"/>
      <text x="26" y="20" font-size="${title.length > 16 ? 10.5 : 13}" font-weight="700" fill="${s.tx}">${esc(title)}</text>
      <text x="12" y="40" font-size="10" font-weight="700" letter-spacing=".1em" fill="${s.tx === "#fff" ? GOLD : s.stroke === CORAL ? CORAL : SLATE}">${esc(s.tag)}</text>
      ${lines.map((l, i) => `<text x="12" y="${58 + i * 15}" font-size="11.5" fill="${sub}">${esc(l)}</text>`).join("")}
      <text x="${w - 10}" y="${ht - 8}" text-anchor="end" font-size="9.5" fill="${sub}">${esc(node)}</text>
      ${p.ready && p.cpu != null ? `<text x="${w - 10}" y="${ht - 21}" text-anchor="end" font-size="9.5" fill="${sub}">cpu ${p.cpu}m</text>` : ""}
      <g transform="translate(12,${ht - 18})"><rect width="11" height="8" rx="2" fill="none" stroke="${sub}" stroke-width="1.1"/><text x="16" y="7.5" font-size="9.5" fill="${sub}">${p.kind === "job" ? "helper job" : "PVC data + WAL"}</text></g>`;
  }

  function showJob(p, st, c) {
    if (["Pending", "Running"].includes(p.phase)) return true;
    if (c.ready >= c.instances) return false;          // the instance it made is up: the finished job has nothing more to say
    const mine = st.pods.filter((q) => q.kind === "job" && q.cluster === p.cluster && q.job === p.job);
    const newest = mine.reduce((a, b) => (a.created > b.created ? a : b));
    return newest === p && Date.now() - new Date(p.created) < 120000;
  }

  /* What the app-writer reports about its own writes (step 2.5 prints it; the server sends `writer`, or null when the line is missing or stale).
     Two short lines inside the cluster frame, left of the service arrows. "down" is shown as "no writes for N s", never as "lost":
     acknowledged writes are not lost, a timed-out insert may even have committed. Details are in the tooltip. */
  function writerText(w, y) {
    if (!w) return "";
    const down = w.state === "down";
    const tip = `since the writer pod started: ${w.ok} writes, ${w.failed} failed attempts, longest outage ${w.max} s. A failed attempt is not a lost write: an insert that timed out may still have committed.`;
    return `<g><title>${esc(tip)}</title>` +
      `<text x="14" y="${y}" font-size="10" font-weight="600" fill="${down ? CORAL : GREEN}">writer · ${down ? `no writes for ${Math.round(w.down)} s` : "writing"}</text>` +
      (w.gap > 0 ? `<text x="14" y="${y + 12}" font-size="10" fill="${SLATE}">last outage ${w.gap} s</text>` : "") + `</g>`;
  }

  /* ── one cluster band ── */
  function drawCluster(c, ci, st, S, A, wanted) {
    const y0 = ci * BAND + 8;
    const members = st.pods.filter((p) => p.cluster === c.name && p.ns === c.ns && (p.kind === "pg" || p.kind === "job") && (p.kind !== "job" || showJob(p, st, c)));
    members.sort((a, b) => (a.kind === "job") - (b.kind === "job") || a.name.localeCompare(b.name));
    const items = c.hibernated && !members.length ? st.pvcs.filter((v) => v.cluster === c.name).map((v) => ({ ghost: v })) : members.slice(0, 6);
    const n = Math.max(items.length, 1), cx0 = 10, cw = 540, gap = 12, ph = 120, py = y0 + 96;
    const pw = Math.min(170, (cw - 24 - (n - 1) * gap) / n);
    const sx = cx0 + 12 + (cw - 24 - (n * pw + (n - 1) * gap)) / 2;
    const cxOf = (i) => sx + i * (pw + gap) + pw / 2, yb = py + ph;
    const healthy = /healthy/i.test(c.phase);
    const col = c.hibernated ? SLATE : healthy ? GREEN : /fail|error/i.test(c.phase + c.reason) ? CORAL : "#b8921f";
    S.push(`<rect x="${cx0}" y="${y0 + 44}" width="${cw}" height="${ph + 100}" rx="12" fill="none" stroke="${MIST}" stroke-dasharray="6 5"/>
      <text x="${cx0 + 14}" y="${y0 + 63}" font-size="10" font-weight="700" letter-spacing=".12em" fill="${SLATE}">CLUSTER ${esc(c.name.toUpperCase())}${c.bootstrap === "recovery" ? " · RECOVERED" : ""}</text>
      <text x="${cx0 + cw - 14}" y="${y0 + 63}" text-anchor="end" font-size="11" font-weight="500" fill="${col}">${esc(c.hibernated ? "hibernated" : c.phase || "creating…")}${c.target && c.primary && c.target !== c.primary ? ` · switching to ${esc(c.target)}` : ""}</text>`);
    // how full the primary's volume is (database size over the volume capacity; green below 70, gold from 70, coral from 85)
    if (c.disk != null) {
      const dc = c.disk >= 85 ? CORAL : c.disk >= 70 ? "#b8921f" : GREEN;
      S.push(`<g><title>${esc("size of the app database over the capacity of the primary's volume. WAL and other databases are not counted, so the real figure is higher.")}</title>` +
        `<rect x="200" y="${y0 + 38}" width="76" height="14" rx="7" fill="#fff" stroke="${dc}" stroke-width="1.2"/>` +
        `<text x="238" y="${y0 + 48}" text-anchor="middle" font-size="9.5" font-weight="700" fill="${dc}">disk ${c.disk}%</text></g>`);
    }
    // services
    const real = members.filter((p) => p.kind === "pg"), idx = {};
    items.forEach((p, i) => { if (p.name) idx[p.name] = i; });
    const prim = real.find((p) => p.role === "primary" && p.ready && !p.deleting && !isFenced(c, p));
    const reps = real.filter((p) => p.role === "replica" && p.ready && !p.deleting && !isFenced(c, p));
    const SVC_X = 300, SVC_W = 116, SVC_GAP = 130, rwC = SVC_X + SVC_W / 2, roC = SVC_X + SVC_GAP + SVC_W / 2;
    [["rw", prim], ["ro", reps.length], ["r", prim || reps.length]].forEach(([s, active], i) => S.push(pill(SVC_X + i * SVC_GAP, y0 + 4, SVC_W, `${c.name}-${s}`, !!active)));
    if (prim && idx[prim.name] != null) A.push(arrow(`M${rwC} ${y0 + 28} L${cxOf(idx[prim.name])} ${py - 1}`, COAL, false, 1.8));
    reps.forEach((r) => { if (idx[r.name] != null) A.push(arrow(`M${roC} ${y0 + 28} L${cxOf(idx[r.name])} ${py - 1}`, SLATE, false, 1.3)); });
    // the writer and the pooler in front of the services (only the main cluster has them). The writer's arrow follows the host it
    // really connects to: through the pooler, or around it straight to -rw
    const app = st.pods.find((p) => p.kind === "app" && p.ready && c.name === "pg-main");
    const pooler = st.poolers.find((x) => x.cluster === c.name), poolPods = pooler ? st.pods.filter((p) => p.kind === "pooler" && p.pooler === pooler.name && p.ns === pooler.ns && p.ready) : [];
    const viaPool = !!(app && pooler && st.app && st.app.host === pooler.name);
    if (pooler) {
      S.push(pill(140, y0 + 4, 128, pooler.name + ` ${poolPods.length}/${pooler.instances} ready`, poolPods.length > 0, TEAL));
      if (poolPods.length) A.push(arrow(`M268 ${y0 + 16} L${SVC_X - 2} ${y0 + 16}`, TEAL, true, 1.6));
    }
    if (app) {
      S.push(pill(10, y0 + 4, 104, "app-writer", true, GREEN));
      S.push(writerText(st.writer, y0 + 77));
      if (viaPool) A.push(arrow(`M114 ${y0 + 16} L138 ${y0 + 16}`, GREEN, true, 1.8));
      else if (pooler) {
        A.push(arrow(`M62 ${y0 + 28} L62 ${y0 + 40} L${SVC_X + 24} ${y0 + 40} L${SVC_X + 24} ${y0 + 29}`, GREEN, true, 1.8));
        S.push(`<text x="72" y="${y0 + 36}" font-size="9.5" fill="${GREEN}">direct to ${esc(c.name)}-rw: not through the pooler</text>`);
      } else A.push(arrow(`M114 ${y0 + 16} L${SVC_X - 2} ${y0 + 16}`, GREEN, true, 1.8));
    }
    // replication curves
    if (prim && idx[prim.name] != null) {
      const px = cxOf(idx[prim.name]);
      real.filter((p) => p.role === "replica").forEach((r, k) => {
        if (idx[r.name] == null) return;
        const rx = cxOf(idx[r.name]), flow = r.ready && !r.deleting, info = (c.repl || []).find((x) => x.app === r.name);
        const sync = info && info.sync && info.sync !== "async", dep = 24 + 12 * k;
        A.push(arrow(`M${px + (rx > px ? 14 : -14)} ${yb} Q${(px + rx) / 2} ${yb + dep * 1.8} ${rx + (rx > px ? -8 : 8)} ${yb + 2}`, flow ? (info && info.lag > 1048576 ? "#b8921f" : BLUE) : CORAL, flow, sync ? 2.8 : 1.8, flow ? null : "3 3"));
      });
    }
    // storage target
    const stor = st.storage || {}, run = st.backups.some((b) => b.cluster === c.name && /running|started|pending/.test(b.phase));
    const sx0 = 590, sy = y0 + 70;
    const store = c.method !== "none" ? c.method : c.bootstrap === "recovery" ? c.source : "none";
    if (store === "barman") {
      const sz = stor.barman != null ? fmtKB(stor.barman) : "";
      S.push(`${cylinder(sx0, sy, 140, "#fff", COAL)}
        <text x="${sx0 + 70}" y="${sy + 42}" text-anchor="middle" font-size="12" font-weight="700" fill="${COAL}">S3 object store</text>
        <text x="${sx0 + 70}" y="${sy + 58}" text-anchor="middle" font-size="10" fill="${SLATE}">${esc(bucketOf(st))}${sz ? " · " + sz : ""}</text>
        <text x="${sx0 + 70}" y="${sy + 94}" text-anchor="middle" font-size="10" font-weight="700" letter-spacing=".08em" fill="${SLATE}">${run ? "BASE BACKUP …" : c.arch && c.arch.failed && !c.arch.ok ? "ARCHIVING FAILED" : "WAL ARCHIVE ✓"}</text>
        ${c.firstRecov ? `<text x="${sx0 + 70}" y="${sy + 109}" text-anchor="middle" font-size="9.5" fill="${SLATE}">recover from ${esc(shortTime(c.firstRecov))}</text>` : ""}`);
      if (c.method === "barman" && prim && idx[prim.name] != null) {
        const px = cxOf(idx[prim.name]);
        A.push(arrow(`M${px} ${yb} L${px} ${yb + 44} L${sx0 - 22} ${yb + 44} L${sx0 - 22} ${sy + 40} L${sx0 - 2} ${sy + 40}`, run ? CORAL : "#b8921f", true, run ? 3.4 : 2));
      }
    } else if (store === "klio") {
      const kp = st.pods.find((p) => p.kind === "klio" && !p.deleting);
      const kn = kp ? (kp.node || "").replace("cnpg-demo-", "") : "";
      S.push(`<rect x="${sx0 - 6}" y="${y0 + 52}" width="156" height="82" rx="9" fill="${kp ? (kp.ready ? "#fff" : WARM) : FROST}" stroke="${kp ? (kp.ready ? TEAL : GOLD) : MIST}" stroke-width="1.6" ${kp && kp.ready ? "" : 'stroke-dasharray="5 4"'}/>
        <text x="${sx0 + 6}" y="${y0 + 72}" font-size="10" font-weight="700" letter-spacing=".1em" fill="${SLATE}">KLIO SERVER</text>
        <text x="${sx0 + 6}" y="${y0 + 90}" font-size="12" font-weight="700" fill="${COAL}">${kp ? esc(kp.name.replace(/-[a-z0-9]{8,10}-[a-z0-9]{5}$/, "")) : "not deployed"}</text>
        <text x="${sx0 + 6}" y="${y0 + 106}" font-size="10" fill="${SLATE}">tier 1 · ${esc(kp && !kp.ready ? statusWord(kp) : kn || "reserved node")}</text>
        <text x="${sx0 + 6}" y="${y0 + 121}" font-size="10" fill="${SLATE}">${stor.klio_base != null ? `base ${fmtKB(stor.klio_base)} · wal ${fmtKB(stor.klio_wal)}` : ""}</text>
        ${kp ? `<circle cx="${sx0 + 136}" cy="${y0 + 66}" r="5" fill="${kp.ready ? GREEN : GOLD}"/>` : ""}
        ${cylinder(sx0 + 12, y0 + 186, 124, "#fff", COAL)}
        <text x="${sx0 + 74}" y="${y0 + 226}" text-anchor="middle" font-size="11" font-weight="700" fill="${COAL}">Tier 2 · S3</text>
        <text x="${sx0 + 74}" y="${y0 + 241}" text-anchor="middle" font-size="10" fill="${SLATE}">klio-bucket${stor.klio != null ? " · " + fmtKB(stor.klio) : ""}</text>`);
      if (kp) A.push(arrow(`M${sx0 + 74} ${y0 + 134} L${sx0 + 74} ${y0 + 196}`, TEAL, true, 2));
      if (c.method === "klio" && prim && idx[prim.name] != null && kp) {
        const px = cxOf(idx[prim.name]);
        A.push(arrow(`M${px} ${yb} L${px} ${yb + 44} L${sx0 - 22} ${yb + 44} L${sx0 - 22} ${y0 + 100} L${sx0 - 7} ${y0 + 100}`, run ? CORAL : TEAL, true, run ? 3.4 : 2));
      }
    }
    // a recovery reading from the object store
    const rj = items.findIndex((p) => p.job === "full-recovery" && p.phase === "Running");
    if (rj >= 0) A.push(arrow(store === "klio"
      ? (c.srcTier === "2"
        ? `M${sx0 + 10} ${y0 + 232} L${cxOf(rj)} ${y0 + 232} L${cxOf(rj)} ${yb + 2}`        // Tier 2: out of the side of the S3 cylinder
        : `M${sx0 - 6} ${y0 + 116} L${sx0 - 16} ${y0 + 116} L${sx0 - 16} ${y0 + 232} L${cxOf(rj)} ${y0 + 232} L${cxOf(rj)} ${yb + 2}`)        // Tier 1: straight from the Klio server box
      : `M${sx0 + 70} ${y0 + 190} L${sx0 + 70} ${yb + 90} L${cxOf(rj)} ${yb + 90} L${cxOf(rj)} ${yb + 2}`, TEAL, true, 2.2));
    // pods
    items.forEach((p, i) => {
      const id = `p-${c.name}-${p.name || p.ghost.name}`; wanted.add(id);
      const x = sx + i * (pw + gap);
      let g = pods[id];
      if (!g) {
        g = svgEl("g", { class: "gpod" }); g.style.opacity = 0; g.style.transform = `translate(${x}px,${py}px)`;
        gPods.append(g); pods[id] = g; requestAnimationFrame(() => requestAnimationFrame(() => (g.style.opacity = 1)));
      }
      g.style.transform = `translate(${x}px,${py}px)`;
      const k = c.ns + "/" + p.name;
      if (p.kind === "pg") {
        if (prev.role[k] && prev.role[k] !== p.role && p.role === "primary") { g.classList.add("promoted"); setTimeout(() => g.classList.remove("promoted"), 1900); }
        prev.role[k] = p.role;
      }
      g.classList.toggle("busy", !!prev.busy[k] && Date.now() - prev.busy[k] < 2500);
      const html = p.ghost
        ? `<rect width="${pw}" height="${ph}" rx="9" fill="${FROST}" stroke="${SLATE}" stroke-dasharray="3 4" stroke-width="1.4"/>
           <text x="12" y="24" font-size="13" font-weight="700" fill="${SLATE}">${esc(p.ghost.name)}</text><text x="12" y="42" font-size="10" font-weight="700" letter-spacing=".1em" fill="${SLATE}">HIBERNATED</text>
           <text x="12" y="62" font-size="11.5" fill="${SLATE}">PVC ${esc(p.ghost.size || "")} kept</text><text x="12" y="78" font-size="11.5" fill="${SLATE}">no compute · zzz</text>`
        : podHtml(p, c, pw, ph);
      if (g.dataset.h !== html) { g.innerHTML = html; g.dataset.h = html; }
    });
    const bits = [`${c.ready}/${c.instances} ready`];
    if (c.ver) bits.push("PostgreSQL " + c.ver);
    if (c.rows != null) bits.push(fmtN(c.rows) + " rows");
    if (c.arch && c.method === "barman") bits.push(`archived ${c.arch.ok}` + (c.arch.failed ? ` (${c.arch.failed} failed)` : ""));
    if (c.fenced.length) bits.push("fenced " + c.fenced.join(","));
    if (app && st.writer && st.writer.failed) bits.push(`${st.writer.failed} failed write attempts`);
    S.push(`<text x="${cx0 + 14}" y="${y0 + 44 + ph + 116}" font-size="10.5" fill="${SLATE}">${esc(bits.join(" · "))}</text>`);
  }

  function updatePlatformPod(e, p) {
    const word = statusWord(p);
    e.className = "pod operator" + (p.ready ? "" : " notready") + (/crash|image/.test(word) ? " crashing" : "");
    const nm = p.name.replace(/-[a-z0-9]{8,10}-[a-z0-9]{5}$/, "");
    const tail = word || (p.kind === "klio" ? (p.node || "").replace("cnpg-demo-", "") : "");
    const open = p.kind === "s3" && p.ready ? ` <button type="button" class="chipbtn" data-open="rustfs" title="open the RustFS console in a new tab (starts a port-forward to localhost)">console ↗</button>` : "";
    e.innerHTML = `<div class="pn" title="${esc(p.name)}"><span class="dotw"></span><span class="nm">${esc(nm)}</span>${tail ? `<span class="nd"> · ${esc(tail)}</span>` : ""}${open}</div>`;
  }

  /* the laptop and the Docker VM, as two chips in the Platform strip: the demo's ceiling, and what the nodes use of it */
  const gb = (b) => (b / 1073741824).toFixed(1) + " GB";
  function machineChips(m) {
    if (!m) return [];
    const chips = [];
    if (m.load != null) chips.push({ key: "machine:host", name: "Laptop", detail: `load ${m.load} of ${m.cpus} CPUs` });
    const bits = [];
    if (m.docker) bits.push(`${m.docker.cpus} CPUs · ${gb(m.docker.mem)}`);
    if (m.nodes) bits.push(`nodes use ${(m.nodes.cpu_m / 1000).toFixed(1)} cores · ${gb(m.nodes.mem)}`);
    if (bits.length) chips.push({ key: "machine:vm", name: "Docker VM", detail: bits.join(" · ") });
    return chips;
  }
  function updateInfoChip(e, c) {
    e.className = "pod operator info";
    e.innerHTML = `<div class="pn"><span class="dotw"></span><span class="nm">${esc(c.name)}</span><span class="nd"> · ${esc(c.detail)}</span></div>`;
  }

  /* time since the demo started (the operator was installed): +00:07, +1:02:05 from one hour, -00:07 before it; "" when unknown */
  function fmtElapsed(s) {
    if (s == null) return "";
    const a = Math.abs(s), hh = Math.floor(a / 3600), mm = String(Math.floor((a % 3600) / 60)).padStart(2, "0"), ss = String(a % 60).padStart(2, "0");
    return (s < 0 ? "-" : "+") + (hh ? `${hh}:${mm}:${ss}` : `${mm}:${ss}`);
  }
  /* the latest events of the demo namespace, newest first. Every text comes from the cluster: it goes through esc(), never in as markup. */
  function drawEvents(rows) {
    evs.innerHTML = rows.length ? rows.map((r) => {
      const clock = r.t ? new Date(r.t * 1000).toTimeString().slice(0, 8) : "";
      return `<div class="ev${r.type === "Warning" ? " warn" : ""}"><span class="el" title="${esc(clock)}">${esc(fmtElapsed(r.elapsed))}</span>` +
        `<span class="ek">${esc(r.kind)}/${esc(r.name)}</span><span class="er">${esc(r.reason)}</span><span class="em">${esc(r.message)}${r.count > 1 ? ` (x${r.count})` : ""}</span></div>`;
    }).join("") : `<div class="ev none">no events yet</div>`;
  }

  /* an ObjectStore is a custom resource, not a pod: one chip in the same style, with the bucket it really points at */
  function updateStoreChip(e, s) {
    e.className = "pod operator";
    e.innerHTML = `<div class="pn" title="ObjectStore ${esc(s.name)}${s.endpoint ? " at " + esc(s.endpoint) : ""}"><span class="dotw"></span><span class="nm">ObjectStore ${esc(s.name)}</span><span class="nd"> · ${esc(s.bucket || "?")}</span></div>`;
  }

  /* ── main update ── */
  function update(st) {
    if (!root) return;
    state = st;
    head.classList.toggle("off", !st.connected);
    paintAge();
    if (!st.connected) { gStatic.innerHTML = `<text x="${W / 2}" y="60" text-anchor="middle" font-size="14" fill="${SLATE}">The kind cluster is not reachable. Run ./00-provision.sh, then reload.</text>`; gArrows.innerHTML = ""; prev.sig = {}; return; }

    // platform strip
    const plat = st.pods.filter((p) => p.kind === "operator" || p.kind === "s3" || p.kind === "klio");
    const seen = new Set();
    plat.forEach((p) => {
      seen.add(p.name); let e = podEls.get(p.name);
      if (!e) { e = h("div"); podEls.set(p.name, e); ctrlPods.append(e); }
      updatePlatformPod(e, p);
    });
    const stores = st.stores || [];
    stores.forEach((s) => {
      const key = "store:" + s.name; seen.add(key); let e = podEls.get(key);
      if (!e) { e = h("div"); podEls.set(key, e); ctrlPods.append(e); }
      updateStoreChip(e, s);
    });
    machineChips(st.machine).forEach((c) => {
      seen.add(c.key); let e = podEls.get(c.key);
      if (!e) { e = h("div"); podEls.set(c.key, e); ctrlPods.append(e); }
      updateInfoChip(e, c);
    });
    for (const [k, e] of podEls) if (!seen.has(k)) { podEls.delete(k); e.remove(); }
    ctrl.style.display = plat.length || stores.length || st.machine ? "" : "none";
    chip.textContent = headline(st);
    drawEvents(st.events || []);

    // graph
    const cl = st.clusters.slice().sort((a, b) => (a.bootstrap === "recovery") - (b.bootstrap === "recovery") || a.name.localeCompare(b.name));
    const S = [], A = [], wanted = new Set();
    for (const c of cl) {
      const k = c.ns + "/" + c.name;
      if (prev.lsn[k] !== undefined && lsnNum(c.wal) > lsnNum(prev.lsn[k]) && c.primary) prev.busy[c.ns + "/" + c.primary] = Date.now();
      prev.lsn[k] = c.wal;
    }
    svg.setAttribute("viewBox", `0 0 ${W} ${Math.max(1, cl.length) * BAND}`);
    if (!cl.length) S.push(`<text x="${W / 2}" y="90" text-anchor="middle" font-size="14" fill="${SLATE}">${st.ops.cnpg ? "No PostgreSQL cluster yet. Deploy one in the Cluster tab." : "Install the operator to begin."}</text>`);
    cl.forEach((c, i) => drawCluster(c, i, st, S, A, wanted));
    for (const id in pods) if (!wanted.has(id)) { const g = pods[id]; delete pods[id]; g.style.opacity = 0; setTimeout(() => g.remove(), 600); }
    const sset = (el, key, html) => { if (prev.sig[key] !== html) { prev.sig[key] = html; el.innerHTML = html; } };
    sset(gStatic, "s", S.join("")); sset(gArrows, "a", A.join(""));

    // backups: a table, newest first
    const list = st.backups.slice(-10).reverse();
    const rows = list.map((b) => `<tr class="${esc(b.phase)}"><td class="bn" title="${esc(b.name)}">${esc(b.name)}</td>` +
      `<td>${b.method.startsWith("klio") ? "klio" : "barman"}</td><td>${esc(shortTime(b.started || b.when))}</td>` +
      `<td>${b.stopped ? esc(shortTime(b.stopped)) : b.phase === "failed" ? "failed" : "running…"}</td></tr>`).join("");
    const html = list.length ? `<table class="bktbl"><thead><tr><th>Backup</th><th>Method</th><th>Started</th><th>Completed</th></tr></thead><tbody>${rows}</tbody></table>`
      : `<span class="lempty" style="padding:0">none yet</span>`;
    if (prev.sig.bk !== html) { prev.sig.bk = html; bks.innerHTML = html; }
  }

  return { mount, update, toggleFull };
})();
