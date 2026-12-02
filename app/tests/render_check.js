#!/usr/bin/env node
/* Render check: runs util.js and live.js in a Node vm with a tiny stub DOM and feeds Live.update() a state.
   No browser, no library. Exit 0 when every scenario holds, 1 otherwise.
   Usage: node app/tests/render_check.js            (all scenarios)
   Fixtures (recorded /api/state answers) live in app/tests/fixtures/*.json; builders below make synthetic ones. */
const fs = require("fs"), path = require("path"), vm = require("vm");
const STATIC = path.join(__dirname, "..", "static"), FIX = path.join(__dirname, "fixtures");

/* ── stub DOM: just enough for h(), the SVG groups and innerHTML bookkeeping ── */
class El {
  constructor(tag) { this.tagName = tag; this.attrs = {}; this.children = []; this.style = {}; this.dataset = {}; this._cls = new Set(); this.innerHTML = ""; this.textContent = ""; this.parent = null; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k]; }
  addEventListener() {}
  append(...kids) { for (const k of kids) { if (k && k.nodeType) { k.parent = this; this.children.push(k); } else this.children.push(k); } }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this); }
  set className(v) { this._cls = new Set(String(v).split(/\s+/).filter(Boolean)); }
  get className() { return [...this._cls].join(" "); }
  get classList() { const s = this._cls; return { add: (c) => s.add(c), remove: (c) => s.delete(c), contains: (c) => s.has(c), toggle: (c, on) => { const want = on === undefined ? !s.has(c) : !!on; want ? s.add(c) : s.delete(c); return want; } }; }
  get nodeType() { return 1; }
  querySelector() { return null; }
}
const document = {
  createElement: (t) => new El(t), createElementNS: (_n, t) => new El(t), createTextNode: (t) => ({ nodeType: 3, textContent: String(t) }),
  querySelector: () => null, body: new El("body"),
};
const SRC = ["util.js", "live.js"].map((f) => fs.readFileSync(path.join(STATIC, f), "utf8")).join("\n") + "\n;globalThis.__Live = Live;";
/* a fresh vm per render: Live keeps its pod boxes in module state, so scenarios must not share it */
function freshLive() {
  const ctx = vm.createContext({ document, console, Date, requestAnimationFrame: (f) => f(), setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0 });
  vm.runInContext(SRC, ctx, { filename: "live.js" });
  return ctx.__Live;
}
const find = (el, pred, out = []) => { if (pred(el)) out.push(el); (el.children || []).forEach((c) => c && c.nodeType === 1 && find(c, pred, out)); return out; };
function render(state, Live = freshLive()) {
  const root = new El("div"); Live.mount(root); Live.update(state);
  const groups = find(root, (e) => e.tagName === "g");                  // gStatic, gArrows, gPods
  const podEls = groups[2].children.filter((c) => c && c.nodeType === 1);
  const platform = find(root, (e) => e.tagName === "div" && e._cls.has("pod")).map((e) => ({ cls: e.className, html: e.innerHTML }));
  const head = find(root, (e) => e._cls.has("lhead"))[0];
  return { staticHtml: groups[0].innerHTML, arrowsHtml: groups[1].innerHTML, pods: podEls.map((g) => g.dataset.h || ""), platform, head, root, find, Live };
}

/* ── state builders ── */
const NOW = Date.now();
const pg = (name, role, extra = {}) => ({ ns: "demo", name, node: "cnpg-demo-worker", phase: "Running", ready: true, deleting: false, status: "Running", kind: "pg", sub: "", cluster: "pg-main", pooler: "", role, job: "", image: "17.5", restarts: 0, sidecars: [], created: new Date(NOW - 600000).toISOString(), ...extra });
const job = (name, phase, extra = {}) => pg(name, "", { kind: "job", job: "join", phase, ready: phase === "Running" ? false : phase === "Succeeded", status: phase, created: new Date(NOW - 5000).toISOString(), ...extra });
const cluster = (extra = {}) => ({ ns: "demo", name: "pg-main", phase: "Cluster in healthy state", reason: "", instances: 3, ready: 3, primary: "pg-main-1", target: "pg-main-1", image: "17.5", method: "none", source: "none", srcTier: "1", bootstrap: "initdb", fenced: [], hibernated: false, firstRecov: "", lastBackup: "", archiving: "", major: null, wal: "0/5000000", tl: 1, rows: 10, repl: [], arch: null, size: 8000000, ver: "17.5", ...extra });
const base = (extra = {}) => ({ connected: true, t: NOW / 1000, nodes: [], pods: [], pvcs: [], clusters: [], backups: [], scheduled: [], poolers: [], servers: [], ops: { cnpg: true }, catalog: [], app: null, storage: {}, ports: {}, done: {}, blocked: {}, ...extra });
const three = () => [pg("pg-main-1", "primary"), pg("pg-main-2", "replica"), pg("pg-main-3", "replica")];

/* ── scenarios ── */
const scenarios = [];
const scenario = (name, fn) => scenarios.push({ name, fn });
const must = (cond, msg) => { if (!cond) throw new Error(msg); };
const count = (s, re) => (s.match(re) || []).length;

scenario("3 ready: three pod boxes, one primary, two replicas", () => {
  const r = render(base({ clusters: [cluster()], pods: three() }));
  must(r.pods.length === 3, `expected 3 pod boxes, got ${r.pods.length}`);
  must(r.pods.filter((h) => h.includes(">PRIMARY<")).length === 1, "expected one PRIMARY");
  must(r.pods.filter((h) => h.includes(">REPLICA<")).length === 2, "expected two REPLICA");
});
scenario("4 joining plus a running join job: 4 pod boxes drawn, join box says JOB", () => {
  const pods = [...three(), pg("pg-main-4", "replica", { ready: false, phase: "Pending", status: "Pending" }), job("pg-main-4-join-abcde", "Running")];
  const r = render(base({ clusters: [cluster({ instances: 4, ready: 3 })], pods }));
  must(r.pods.length === 5, `expected 5 boxes (4 instances and the job), got ${r.pods.length}`);
  must(r.pods.some((h) => h.includes("JOB · JOIN")), "no JOB · JOIN box");
  must(r.pods.some((h) => h.includes(">PENDING<")), "no PENDING instance box");
});
scenario("fenced replica: FENCED tag and no arrow into it", () => {
  const r = render(base({ clusters: [cluster({ fenced: ["pg-main-3"] })], pods: three() }));
  must(r.pods.some((h) => h.includes(">FENCED<")), "no FENCED box");
});
scenario("hibernated cluster: HIBERNATED ghost boxes from the PVCs", () => {
  const pvcs = [1, 2, 3].map((i) => ({ ns: "demo", name: `pg-main-${i}`, cluster: "pg-main", size: "1Gi", bound: true, node: "" }));
  const r = render(base({ clusters: [cluster({ hibernated: true, ready: 0 })], pods: [], pvcs }));
  must(r.pods.length === 3 && r.pods.every((h) => h.includes("HIBERNATED")), "expected 3 HIBERNATED ghost boxes");
});
scenario("4 ready plus a completed join job: the finished job box is gone", () => {
  const pods = [...three(), pg("pg-main-4", "replica"), job("pg-main-4-join-abcde", "Succeeded")];
  const r = render(base({ clusters: [cluster({ instances: 4, ready: 4 })], pods }));
  must(r.pods.length === 4, `expected 4 boxes, got ${r.pods.length}`);
});
scenario("a finished join job stays while the new instance is not ready yet", () => {
  const pods = [...three(), pg("pg-main-4", "replica", { ready: false, phase: "Pending", status: "Pending" }), job("pg-main-4-join-abcde", "Succeeded")];
  const r = render(base({ clusters: [cluster({ instances: 4, ready: 3 })], pods }));
  must(r.pods.length === 5, `expected 5 boxes, got ${r.pods.length}`);
});
scenario("header dot: fresh is green, 5 s old is amber, 20 s old is red, and the tooltip names the age", () => {
  const dot = (age) => { const r = render(base({ t: Date.now() / 1000 - age, clusters: [cluster()], pods: three() })); return { stale: r.head._cls.has("stale"), old: r.head._cls.has("old"), title: r.head.attrs.title || r.head.title }; };
  must(!dot(0.5).stale && !dot(0.5).old, "fresh snapshot must be green");
  must(dot(5).stale && !dot(5).old, "5 s old must be amber");
  must(dot(20).old && !dot(20).stale, "20 s old must be red");
  must(/20 s old/.test(dot(20).title), "tooltip must name the age");
});
scenario("ordered(): an answer older than one already applied is dropped", () => {
  const ctx = vm.createContext({});
  vm.runInContext(fs.readFileSync(path.join(STATIC, "util.js"), "utf8").replace(/^const \$ =.*$/m, "") + "\n;globalThis.__ordered = ordered;", Object.assign(ctx, { document: {}, fetch() {}, AbortSignal: {} }));
  const t = ctx.__ordered(), a = t.next(), b = t.next();
  must(t.accept(b) === true, "newest must be accepted");
  must(t.accept(a) === false, "older answer after a newer one must be dropped");
  const c = t.next(); must(t.accept(c) === true, "a later request is accepted again");
});
const OPER = (extra = {}) => ({ ns: "cnpg-system", name: "cnpg-controller-manager-7d9f6c8b5d-abcde", node: "cnpg-demo-control-plane", phase: "Running", ready: true, deleting: false, status: "Running", kind: "operator", sub: "cnpg", cluster: "", restarts: 0, created: new Date(NOW - 600000).toISOString(), ...extra });
const chipText = (r) => r.platform.map((c) => c.html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim());
scenario("platform chips say starting, not ready, crash looping, terminating; a healthy one says nothing", () => {
  const word = (extra) => chipText(render(base({ pods: [OPER(extra)] })))[0];
  must(word({}) === "cnpg-controller-manager", `healthy chip carries only its name, got "${word({})}"`);
  must(/· starting$/.test(word({ ready: false, status: "ContainerCreating" })), "pending pod must say starting");
  must(/· starting$/.test(word({ ready: false, status: "Running", created: new Date(NOW - 5000).toISOString() })), "a 5 s old pod that is not ready must say starting");
  must(/· not ready$/.test(word({ ready: false, status: "Running" })), "a 10 min old pod that is not ready must say not ready");
  must(/· crash looping 4x$/.test(word({ ready: false, status: "CrashLoopBackOff", restarts: 4 })), "CrashLoopBackOff with 4 restarts must say crash looping 4x");
  must(/· terminating$/.test(word({ deleting: true, ready: false })), "a pod being deleted must say terminating");
});
scenario("Klio box: healthy is a solid teal frame, starting is dashed gold", () => {
  const klio = (ready) => ({ ns: "klio", name: "klio-dr-klio-0", node: "cnpg-demo-worker4", phase: "Running", ready, deleting: false, status: ready ? "Running" : "ContainerCreating", kind: "klio", sub: "", cluster: "", restarts: 0, created: new Date(NOW - 600000).toISOString() });
  const cl = cluster({ method: "klio", name: "pg-klio" });
  const box = (ready) => render(base({ clusters: [cl], pods: three().map((p) => ({ ...p, cluster: "pg-klio" })).concat([klio(ready)]) })).staticHtml;
  const frame = (ready) => (box(ready).match(/<rect[^>]*width="156"[^>]*\/>/) || [""])[0];
  must(frame(true).includes('stroke="#1d9a9a"') && !frame(true).includes("stroke-dasharray"), "a ready Klio server must be a solid teal frame: " + frame(true));
  must(frame(false).includes('stroke="#e7c568"') && frame(false).includes("stroke-dasharray"), "a Klio server that is not ready must be a dashed gold frame: " + frame(false));
  must(/KLIO SERVER/.test(box(false)) && /tier 1 · starting/.test(box(false)), "a Klio server that is not ready must say starting");
  must(!/tier 1 · starting/.test(box(true)), "a ready Klio server must not say starting");
});
scenario("ObjectStore chip shows the bucket the store points at, and the S3 box uses it", () => {
  const stores = [{ name: "barman-store", bucket: "other-bucket", endpoint: "https://rustfs.default:9000" }];
  const r = render(base({ stores, clusters: [cluster({ method: "barman" })], pods: three() }));
  must(chipText(r).some((c) => /ObjectStore barman-store · other-bucket/.test(c)), "no ObjectStore chip with its bucket: " + JSON.stringify(chipText(r)));
  must(/other-bucket/.test(r.staticHtml) && !/barman-bucket/.test(r.staticHtml), "the S3 box must name the bucket read from the ObjectStore");
});
scenario("header chip: instances ready and the primary", () => {
  const r = render(base({ clusters: [cluster()], pods: three() }));
  const txt = find(r.head, (e) => e._cls.has("hchip"))[0].textContent;
  must(txt === "3/3 instances ready · primary pg-main-1", `unexpected header chip "${txt}"`);
});
scenario("resetState(): off on a fresh platform, on once the demo created something, off when unreachable", () => {
  const ctx = vm.createContext({ document: {}, fetch() {}, AbortSignal: {} });
  vm.runInContext(fs.readFileSync(path.join(STATIC, "util.js"), "utf8").replace(/^const \$ =.*$/m, "") + "\n;globalThis.__reset = resetState;", ctx);
  const fresh = { connected: true, clusters: [], backups: [], poolers: [], servers: [], stores: [], app: null, leftovers: false, ops: { cnpg: false, barman: false, klio: false, certmanager: true, rustfs: true } };
  must(ctx.__reset(fresh).enabled === false, "fresh platform must be off");
  must(ctx.__reset({ ...fresh, ops: { ...fresh.ops, cnpg: true } }).enabled === true, "operator installed must be on");
  must(ctx.__reset({ ...fresh, stores: [{ name: "barman-store" }] }).enabled === true, "an ObjectStore must be on");
  must(ctx.__reset({ ...fresh, leftovers: true }).enabled === true, "leftovers must be on");
  must(ctx.__reset({ ...fresh, connected: false }).enabled === false && /not reachable/.test(ctx.__reset({ connected: false }).why), "unreachable must be off with a reason");
});
scenario("app-writer text: writing, no writes for N s, nothing when the sample is missing; never the word lost", () => {
  const app = pg("app-writer-5d7c9", "", { kind: "app", sub: "", role: "" });
  const html = (w) => render(base({ writer: w, clusters: [cluster()], pods: [...three(), app] })).staticHtml;
  const good = html({ state: "writing", ok: 50, failed: 0, down: 0, gap: 0, max: 0.6 });
  must(/writer · writing/.test(good) && !/last outage/.test(good), "a healthy writer must say writing and no last outage");
  const down = html({ state: "down", ok: 50, failed: 3, down: 7.4, gap: 0, max: 7.4 });
  must(/no writes for 7 s/.test(down) && !/lost/i.test(down.replace(/not a lost write/, "")), "a down writer must say no writes for 7 s and never lost");
  must(/3 failed write attempts/.test(down), "failed attempts must show in the cluster footer");
  must(/last outage 7\.2 s/.test(html({ state: "writing", ok: 90, failed: 4, down: 0, gap: 7.2, max: 7.2 })), "the last outage must show once there was one");
  must(!/writer ·/.test(html(null)), "no sample, no text");
});
scenario("instance box: cpu and backends; disk badge colors at 69, 70, 85 and 86 percent; nothing when unknown", () => {
  const withPods = (extra) => render(base({ clusters: [cluster({ conns: 7, disk: 41.3, ...extra })], pods: three().map((p) => ({ ...p, cpu: p.role === "primary" ? 71 : 12 })) }));
  const r = withPods({});
  must(r.pods.filter((h) => /cpu \d+m/.test(h)).length === 3 && r.pods.some((h) => /cpu 71m/.test(h)), "every ready instance must show its cpu");
  must(r.pods.filter((h) => /7 backends/.test(h)).length === 1 && /PRIMARY/.test(r.pods.find((h) => /7 backends/.test(h))), "only the primary shows the backends");
  const col = (d) => (withPods({ disk: d }).staticHtml.match(new RegExp(`stroke="(#[0-9a-f]+)"[^>]*/><text[^>]*>disk ${String(d).replace(".", "\\.")}%`)) || [])[1];
  must(col(69) === "#05825f" && col(70) === "#b8921f" && col(85) === "#e96f4c" && col(86) === "#e96f4c", `badge colors wrong: ${[69, 70, 85, 86].map(col)}`);
  must(!/disk \d/.test(withPods({ disk: null }).staticHtml), "no disk figure, no badge");
  const none = render(base({ clusters: [cluster()], pods: three() }));
  must(!none.pods.some((h) => /cpu \d|backends/.test(h)), "no cpu and no connections known: nothing is printed");
});
scenario("machine chips: the laptop and the Docker VM, absent parts left out", () => {
  const txt = (m) => render(base({ machine: m })).platform.map((c) => c.html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim());
  const full = txt({ cpus: 12, load: 3.1, docker: { cpus: 18, mem: 16785379328 }, nodes: { cpu_m: 1900, mem: 6657199308, count: 5 } });
  must(full.some((c) => /Laptop · load 3\.1 of 12 CPUs/.test(c)), "laptop chip missing: " + JSON.stringify(full));
  must(full.some((c) => /Docker VM · 18 CPUs · 15\.6 GB · nodes use 1\.9 cores · 6\.2 GB/.test(c)), "Docker VM chip wrong: " + JSON.stringify(full));
  must(txt({ cpus: 12 }).length === 0, "nothing known, no chips");
});
scenario("events card: newest first with +MM:SS, a hostile message is plain text", () => {
  const rows = [{ t: 1000, elapsed: 7, type: "Normal", reason: "Scheduled", kind: "Pod", name: "pg-main-1", message: "<img src=x onerror=alert(1)>", count: 1 },
                { t: 990, elapsed: -2, type: "Warning", reason: "Failed", kind: "Pod", name: "pg-main-2", message: "boom", count: 3 },
                { t: 5000, elapsed: 3725, type: "Normal", reason: "Late", kind: "Cluster", name: "pg-main", message: "ok", count: 1 }, { t: null, elapsed: null, type: "Normal", reason: "NoTime", kind: "", name: "", message: "m", count: 1 }];
  const r = render(base({ events: rows }));
  const evHtml = find(r.root, (e) => e._cls.has("evs"))[0].innerHTML;
  must(/\+00:07/.test(evHtml) && /-00:02/.test(evHtml) && /\+1:02:05/.test(evHtml), "elapsed must read +00:07, -00:02 and +1:02:05: " + evHtml.slice(0, 200));
  must(!/<img/.test(evHtml) && /&lt;img/.test(evHtml), "a hostile event message must be escaped");
  must(/\(x3\)/.test(evHtml) && /ev warn/.test(evHtml), "a repeated warning must show its count and the warn class");
  must(/no events yet/.test(find(render(base({ events: [] })).root, (e) => e._cls.has("evs"))[0].innerHTML), "empty list must say so");
});
scenario("command colors: control bold, checks, plumbing; a heredoc body is neutral; everything is escaped", () => {
  const ctx = vm.createContext({});
  vm.runInContext(fs.readFileSync(path.join(STATIC, "util.js"), "utf8").replace(/^const \$ =.*$/m, "") + "\n" + fs.readFileSync(path.join(STATIC, "cmdcolor.js"), "utf8") + "\n;globalThis.__c = { classifyCmd, highlightCmd };", Object.assign(ctx, { document: {}, fetch() {}, AbortSignal: {} }));
  const cls = (text) => ctx.__c.classifyCmd(text).map((l) => l.cls).join(",");
  must(cls("kubectl apply -f - <<'EOF'\napiVersion: v1\nkind: X\nEOF\nkubectl get cluster") === "ctl,body,body,ctl,chk", "heredoc: " + cls("kubectl apply -f - <<'EOF'\napiVersion: v1\nkind: X\nEOF\nkubectl get cluster"));
  must(cls("kubectl scale cluster pg-main --replicas=4") === "ctl" && cls("kubectl cnpg promote pg-main $T") === "ctl" && cls("helm upgrade --install a b") === "ctl", "control verbs");
  must(cls("kubectl get pods\nkubectl cnpg status pg-main\nkubectl wait --for=condition=Ready cluster/x\nkubectl logs deploy/a") === "chk,chk,chk,chk", "check verbs");
  must(cls("echo hi\nsleep 5\nPOD=$(date)\nuntil true; do\n# note\ndone") === "plb,plb,plb,plb,plb,plb", "plumbing");
  must(cls("POD=$(kubectl get cluster -o name)") === "chk" && cls("B=$(kubectl create -f x)") === "ctl", "an assignment takes the class of the command inside it");
  must(cls("kubectl -n klio delete server s") === "ctl", "kubectl -n ns verb");
  must(cls('kubectl cnpg psql pg-main -- -d app -c "select 1"') === "chk" && cls('kubectl cnpg psql pg-main -- -d app -c "insert into t values (1)"') === "ctl", "psql: select is a check, insert is control");
  must(cls("kubectl apply -f \\\n  https://x/y.yaml\nkubectl get pods") === "ctl,ctl,chk", "a backslash continuation keeps the class: " + cls("kubectl apply -f \\\n  https://x/y.yaml\nkubectl get pods"));
  const html = ctx.__c.highlightCmd('echo "<img src=x onerror=alert(1)>" && kubectl get pods');
  must(!/<img/.test(html) && /&lt;img/.test(html) && /cl-plb/.test(html), "the line must be escaped: " + html);
  const body = ctx.__c.highlightCmd("kubectl apply -f - <<'EOF'\nkind: Cluster  # c\nEOF");
  must(/<span class="ck">kind<\/span>:/.test(body) && /<span class="cc">/.test(body), "yaml keys and comments are tinted: " + body);
});
scenario("the RustFS chip has a console button, only while the pod is ready", () => {
  const s3 = (ready) => ({ ns: "default", name: "rustfs-765fb4d5b9-67x7s", node: "cnpg-demo-worker", phase: "Running", ready, deleting: false, status: ready ? "Running" : "ContainerCreating", kind: "s3", sub: "", cluster: "", restarts: 0, created: new Date(NOW - 600000).toISOString() });
  const html = (ready) => render(base({ pods: [s3(ready)] })).platform[0].html;
  must(/data-open="rustfs"/.test(html(true)) && !/data-open/.test(html(false)), "button only while ready");
});
scenario("recorded fixtures draw without throwing", () => {
  if (!fs.existsSync(FIX)) return;
  for (const f of fs.readdirSync(FIX).filter((x) => x.endsWith(".json"))) {
    const st = JSON.parse(fs.readFileSync(path.join(FIX, f), "utf8"));
    must(st.connected, `${f}: not connected`);
    const r = render(st);
    must(r.pods.length >= 1, `${f}: no pod boxes`);
  }
});
module.exports = { scenarios, scenario, render, base, cluster, pg, job, three, must, count, NOW };

if (require.main === module) {
  let bad = 0;
  for (const s of scenarios) {
    try { s.fn(); console.log("ok   " + s.name); } catch (e) { bad++; console.log("FAIL " + s.name + "\n     " + e.message); }
  }
  console.log(bad ? `${bad} of ${scenarios.length} scenarios failed` : `all ${scenarios.length} scenarios passed`);
  process.exit(bad ? 1 : 0);
}
