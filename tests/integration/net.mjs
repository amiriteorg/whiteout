// Black-box test of the room server over real WebSockets. Usage: node tests/integration/net.mjs
// Starts its own server on a loopback port with a short seat hold. Needs no packages (Node 22+).
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import net from "node:net";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const PORT = 19080, ROOM = "TEST42", HOLD = 4;
const BUILD = readFileSync(path.join(root, "game/scripts/core/config.gd"), "utf8").match(/BUILD := "([^"]+)"/)[1];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let checks = 0, failures = 0;
const check = (ok, what, detail = "") => {
  checks++;
  if (!ok) failures++;
  console.log(`${ok ? "  ok  " : " FAIL "} ${what}${detail !== "" ? `  (${detail})` : ""}`);
};

const server = spawn(path.join(root, "tools/godot.sh"), ["--headless", "--path", path.join(root, "game"), "--",
  "--server", `--port=${PORT}`, `--room=${ROOM}`, `--hold=${HOLD}`], { stdio: ["ignore", "pipe", "pipe"] });
let log = "";
server.stdout.on("data", (d) => (log += d));
server.stderr.on("data", (d) => (log += d));
process.on("exit", () => server.kill("SIGKILL"));

class Client {
  constructor(name, opts = {}) {
    Object.assign(this, { name, msgs: [], bytes: 0, seq: 0, closed: null, raw: "", snap: null });
    this.ws = new WebSocket(`ws://127.0.0.1:${PORT}`);
    this.ws.onmessage = (e) => {
      this.bytes += e.data.length;
      this.raw += e.data + "\n";
      const m = JSON.parse(e.data);
      if (m.t === "s") { this.snap = m; this.snaps = (this.snaps ?? 0) + 1; } else this.msgs.push(m);
    };
    this.ws.onclose = (e) => (this.closed = e.code);
    this.opened = new Promise((r, j) => { this.ws.onopen = r; this.ws.onerror = j; });
    this.opts = opts;
  }
  send(t, f = {}) { this.ws.send(JSON.stringify({ v: 1, t, ...f })); }
  async join(extra = {}) {
    await this.opened;
    this.send("join", { room: ROOM, name: this.name, build: BUILD, token: "", look: 0, ...extra });
    this.welcome = await this.wait((m) => m.t === "welcome" || m.t === "err");
    if (this.welcome?.t === "welcome") this.seq = this.welcome.seq;
    return this.welcome;
  }
  async wait(pred, ms = 3000) {
    const end = Date.now() + ms;
    while (Date.now() < end) {
      const hit = this.msgs.find((m) => !m.used && pred(m));
      if (hit) { hit.used = true; return hit; }
      await sleep(5);
    }
    return null;
  }
  async until(pred, ms = 3000) {
    const end = Date.now() + ms;
    while (Date.now() < end) { if (pred()) return true; await sleep(5); }
    return false;
  }
  async act(target, action, arg = "") {
    const req = (this.req = (this.req ?? 0) + 1);
    this.send("act", { req, target, action, arg });
    return (await this.wait((m) => m.t === "res" && m.req === req))?.code;
  }
  cmds(n, f = {}) {
    const c = [];
    for (let i = 0; i < n; i++) c.push([++this.seq, f.x ?? 0, f.y ?? 0, f.yaw ?? 0, f.pitch ?? 0, f.b ?? 0]);
    this.send("in", { c, rt: this.snap?.k ?? 0 });
  }
  get pos() { const p = this.snap.p.find((p) => p[0] === this.welcome.id); return [p[1], p[2], p[3]]; }
}
const flat = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2]);

async function main() {
  for (let i = 0; i < 300 && !log.includes("READY"); i++) await sleep(100);
  check(log.includes("READY"), "server starts");
  if (!log.includes("READY")) return;

  console.log("joining");
  const bad = new Client("x"); await bad.opened; bad.send("join", { room: "NOPE", name: "x", build: BUILD });
  check((await bad.wait((m) => m.t === "err"))?.code === "bad_room", "a wrong room code is refused");
  check(await bad.until(() => bad.closed === 4003), "and the socket closes with 4003", bad.closed);
  const old = new Client("x"); await old.opened; old.send("join", { room: ROOM, name: "x", build: "0.0.1" });
  check((await old.wait((m) => m.t === "err"))?.code === "version", "another build is refused");

  const [a, b, c, d] = ["Ada", "Bo", "Cy", "Di"].map((n) => new Client(n));
  for (const p of [a, b, c, d]) await p.join();
  check([a, b, c, d].every((p) => p.welcome?.t === "welcome"), "four players join");
  check(new Set([a, b, c, d].map((p) => p.welcome.id)).size === 4, "with four different seats");
  check(new Set(d.welcome.roster.map((r) => r[2])).size === 4, "and four different characters although all asked for the same one");
  const tokens = [a, b, c, d].map((p) => p.welcome.token);
  check(tokens.every((t) => /^[0-9a-f]{32}$/.test(t)) && new Set(tokens).size === 4, "each with its own 128-bit token");
  const e = new Client("Ed"); await e.join();
  check(e.welcome?.t === "welcome" && new Set(e.welcome.roster.map((r) => r[0])).size === 5, "a fifth gets the last seat");
  const f = new Client("Fy");
  check((await f.join())?.code === "room_full", "a sixth is told the room is full");
  await a.until(() => a.snap && b.snap && c.snap && d.snap);

  const party = [a, b, c, d, e];
  const seats = new Set(party.map((p) => p.welcome.id));
  check(seats.size === 5 && e.welcome.roster.length === 5 && e.welcome.roster.every(([id]) => seats.has(id)), "the fifth sees exactly the five seats assigned");
  tokens.push(e.welcome.token);
  check(/^[0-9a-f]{32}$/.test(e.welcome.token) && new Set(tokens).size === 5, "the fifth has a separate 128-bit token");
  check(await a.until(() => party.every((p) => p.snap?.p.length === 5)), "all five see a full snapshot");

  console.log("moving");
  const start = a.pos;
  for (let i = 0; i < 60; i++) { a.cmds(2, { y: -1, b: 32 }); await sleep(33.3); }
  await sleep(150);
  const fair = flat(start, a.pos);
  check(fair > 4 && fair < 15, "two seconds of sprinting moves a player a sane distance", fair.toFixed(1) + " m");
  check(a.snap.a === a.seq, "every command is acknowledged");
  check(await b.until(() => { const p = b.snap.p.find((p) => p[0] === a.welcome.id); return Math.hypot(p[1] - a.pos[0], p[3] - a.pos[2]) < 0.05; }), "the others see it");
  // The cheat: the same two seconds, with five times the commands.
  const s2 = b.pos;
  for (let i = 0; i < 60; i++) { b.cmds(8, { y: -1, b: 32 }); await sleep(33.3); }
  await sleep(150);
  check(flat(s2, b.pos) < fair * 1.45 + 4, "sending four times the commands doesn't make a player faster", flat(s2, b.pos).toFixed(1) + " m");

  console.log("talking");
  const quiet = [a, b, c, d].map((p) => p.raw.length);
  a.send("say", { to: -1, text: "Meet me at the bridge\u202e\u0007" });
  check((await b.wait((m) => m.t === "said"))?.text === "Meet me at the bridge", "a written line reaches everybody, without its control characters");
  await d.wait((m) => m.t === "said"); await c.wait((m) => m.t === "said"); await a.wait((m) => m.t === "said");
  a.send("say", { to: b.welcome.id, text: "only for you 7319" });
  check((await b.wait((m) => m.t === "said" && m.to === b.welcome.id))?.from === a.welcome.id, "a private one reaches the one it was for");
  await sleep(200);
  check(!c.raw.includes("7319") && !d.raw.includes("7319") && !e.raw.includes("7319") && a.raw.includes("7319"), "and nobody else");
  for (let i = 0; i < 12; i++) a.send("say", { to: -1, text: "flood " + i });
  check((await a.wait((m) => m.t === "err" && m.code === "slower")) !== null, "a flood is slowed down");
  await sleep(200);
  check(b.msgs.filter((m) => m.t === "said" && m.text.startsWith("flood")).length <= 5, "and doesn't get through");
  check((await a.act("self", "mark", "danger")) === "", "a player can point at something");
  const mark = await d.until(() => d.msgs.some((m) => m.t === "ev" && m.e.some((e) => e[0] === "mark" && e[1] === a.welcome.id && e[2] === "danger")));
  check(mark, "and the others see where");
  check((await a.act("self", "way", "40,-20")) === "" && (await a.act("self", "way", "99999,0")) === "range", "a waypoint stays inside the valley");
  check((await a.act("self", "begin")) === "" , "beginning a game that has begun does nothing");
  check((await a.act("self", "look", "3")) === "too_early", "nobody changes who they are halfway");

  console.log("refusing");
  check((await a.act("clue_archive_a", "examine")) === "range", "a clue across the map is out of range");
  check((await a.act("nothing", "examine")) === "unknown", "an invented place is unknown");
  check((await a.act("1", "revive")) === "unknown", "nobody can revive a healthy player");
  check((await a.act("x", "share", "e10")) === "not_yours", "a fact you don't hold can't be shared");
  check((await a.act("x", "again")) === "too_early", "the story can't be restarted halfway");
  check(["", "cooldown"].includes(await a.act("x", "sight")) && (await a.act("x", "sight")) === "cooldown", "Snowsight has a cooldown");
  for (const junk of ["", "[", "null", '{"v":1}', '{"v":1,"t":"in","c":[[1,1e999,0,0,0,0]],"rt":0}', '{"v":1,"t":"in","c":[],"rt":0}',
    '{"v":1,"t":"act","req":1,"target":{},"action":"examine"}', '{"v":1,"t":"nope"}', '{"v":1,"t":"join","room":[],"name":1}']) c.ws.send(junk);
  c.ws.send("x".repeat(5000));
  c.ws.send(new Uint8Array([1, 2, 3]));
  check((await c.wait((m) => m.t === "err"))?.code === "bad_msg", "malformed frames get an error");
  await sleep(200);
  check(c.closed === null, "and a few of them don't cost a player the seat");
  for (let i = 0; i < 12; i++) c.ws.send("[");
  check(await c.until(() => c.closed === 4008), "but persistent abuse does", c.closed);
  const raw = net.connect(PORT, "127.0.0.1"); raw.on("error", () => {}); raw.write("GET / HTTP/1.1\r\n\r\n garbage \r\n\r\n");
  await sleep(300); raw.destroy();
  const n0 = a.snaps; await sleep(500);
  check(a.snaps - n0 >= 6, "everyone else keeps playing through all of it", `${a.snaps - n0} snapshots in 0.5 s`);

  console.log("returning");
  const c2 = new Client("Cy"); await c2.join({ token: tokens[2] });
  check(c2.welcome?.t === "welcome" && c2.welcome.id === c.welcome.id, "a dropped player returns to the same seat");
  check(c2.welcome.token !== tokens[2], "with a new token");
  const thief = new Client("Th");
  check((await thief.join({ token: tokens[2] }))?.code === "room_full", "the old token no longer works");
  const where = d.pos;
  const d2 = new Client("Di"); await d2.join({ token: tokens[3] });
  check((await d.wait((m) => m.t === "err"))?.code === "replaced" && (await d.until(() => d.closed === 4005)), "a second window takes over from the first");
  await d2.until(() => d2.snap);
  check(flat(where, d2.pos) < 0.5, "standing where they stood");
  b.ws.close();
  await sleep(1500);
  check(a.snap.p.some((p) => p[0] === b.welcome.id && p[9] & 32), "a dropped player's body waits");
  const early = new Client("Ev");
  check((await early.join())?.code === "room_full", "and the seat is held for them");
  await sleep(HOLD * 1000);
  const late = new Client("Ev");
  check((await late.join())?.t === "welcome", "then it is free again");

  console.log("keeping secrets");
  const truth = JSON.parse(readFileSync(path.join(root, "server_content/cases/silent_relay.json"), "utf8"));
  const seen = [a, b, c, d, c2, d2, late, e, f, thief].map((p) => p.raw).join("\n");
  const secrets = [...[...truth.secrets, ...truth.wilds].map((s) => s.text), ...Object.values(truth.facts).flatMap((f) => [f.title, f.text]), ...truth.chain.flat().filter((s) => typeof s === "string"),
    ...Object.values(truth.resolution.hints), truth.resolution.solved, ...Object.values(truth.endings).map((x) => x.text)];
  const leaked = secrets.filter((s) => s && s.length > 8 && seen.includes(JSON.stringify(s).slice(1, -1)));
  check(leaked.length === 0, `none of ${secrets.length} clue, solution and ending texts was sent before anyone earned it`, leaked.length ? leaked[0].slice(0, 60) : "");
  check(!seen.includes('"culprit"') && !seen.includes('"resolution"'), "nor the name of any answer field");
  check(!tokens.some((t, i) => party.some((p, j) => i !== j && p.raw.includes(t))), "no player receives another's token");

  console.log("cost");
  const from = Date.now(), bytes = a.bytes;
  await sleep(2000);
  const kbps = ((a.bytes - bytes) * 8) / (Date.now() - from);
  check(kbps < 250, "traffic per player stays modest", kbps.toFixed(0) + " kbit/s before compression");
  const t = []; for (let i = 0; i < 20; i++) { const s = performance.now(); a.send("ping", { n: i }); await a.wait((m) => m.t === "pong" && m.n === i); t.push(performance.now() - s); }
  t.sort((x, y) => x - y);
  check(t[18] < 50, "loopback round trip", `p50 ${t[10].toFixed(0)} ms, p95 ${t[18].toFixed(0)} ms`);
  // The garbage HTTP request above makes the engine log this one line; anything else is a fault.
  const expected = "ERROR: Not enough response headers, got: 1, expected >= 4.";
  const errors = log.split("\n").filter((l) => /SCRIPT ERROR|USER ERROR|^ERROR/.test(l) && l !== expected);
  check(errors.length === 0, "no script errors in the server log", errors.slice(0, 3).join(" | "));
}

await main().catch((e) => { failures++; console.error(e); });
console.log(`${failures ? "FAIL" : "PASS"} ${checks} checks, ${failures} failures`);
if (failures) console.log("--- server log tail\n" + log.split("\n").slice(-25).join("\n"));
process.exit(failures ? 1 : 0);
