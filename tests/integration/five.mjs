// node tests/integration/five.mjs               eight minutes, production 90s reconnect windows
// node tests/integration/five.mjs --smoke      short fixture and lifecycle check only
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { loadavg, tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const smoke = process.argv.includes("--smoke");
const seconds = smoke ? 15 : 480, hold = smoke ? 5 : 90;
const reserve = createServer().listen(0, "127.0.0.1");
await new Promise(resolve => reserve.once("listening", resolve));
const { port } = reserve.address();
await new Promise(resolve => reserve.close(resolve));
const dir = mkdtempSync(join(tmpdir(), "whiteout-"));
const children = [], lags = [20, 40, 60, 90, 140];
const report = (event, data) => console.log(event, JSON.stringify({ ...data, load: loadavg().map(x => +x.toFixed(2)) }));
const rss = p => Number(execFileSync("ps", ["-o", "rss=", "-p", String(p.pid)], { encoding: "utf8" }).trim()) * 1024;
let failure;
const stop = () => {
  for (const p of children) if (!p.closed) p.kill("SIGKILL");
  rmSync(dir, { recursive: true, force: true });
};
process.on("exit", stop);
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => process.exit(1));
function launch(name, side, ...args) {
  const control = join(dir, name);
  const p = spawn(join(root, "tools/godot.sh"), ["--headless", "--path", join(root, "game"), "--max-fps", side === "host" ? "60" : "30",
    "-s", `../tests/integration/five_${side}.gd`, "--", "--room=FIVE42", `--control=${control}`, ...args]);
  children.push(p);
  Object.assign(p, { name, control, rows: [], tail: [] });
  p.on("error", err => failure ??= err);
  p.on("close", code => {
    p.closed = true;
    if (!p.stopping || code !== 0) failure ??= Error(`${name} exited with ${code}`);
  });
  for (const stream of [p.stdout, p.stderr]) {
    createInterface({ input: stream }).on("line", line => {
      p.tail.push(line);
      if (p.tail.length > 10) p.tail.shift();
      if (line.includes("SCRIPT ERROR") || line.includes("Invalid polygon data")) failure ??= Error(`${name}: ${line}`);
      if (line.startsWith("READY ")) p.ready = true;
      if (line.includes("resumed=true")) p.resumed = true;
      if (!line.startsWith("FIVE ")) return;
      const row = JSON.parse(line.slice(5));
      if ("failed" in row) failure ??= Error(`${name}: ${row.failed}`);
      if (row.unreadable) failure ??= Error(`${name} skipped ${row.unreadable} messages`);
      p.rows.push(row);
    });
  }
  return p;
}
async function wait(test, why, ms = 30000) {
  const until = performance.now() + ms;
  for (;;) {
    if (failure) throw failure;
    if (test()) return;
    if (performance.now() > until) throw Error("Timeout " + why);
    await sleep(50);
  }
}
async function take(p, key, ms) {
  await wait(() => p.rows.some(r => key in r), `${p.name} ${key}`, ms);
  return p.rows.splice(p.rows.findIndex(r => key in r), 1)[0];
}
function send(p, command) {
  if (command === "leave" || command === "stop") p.stopping = true;
  writeFileSync(p.control + ".tmp", command);
  renameSync(p.control + ".tmp", p.control);
}
function ask(p, command) {
  send(p, command);
  return take(p, command);
}
async function connect(name, i) {
  const p = launch(name, "client", "--bot", ...(name === "Late" ? ["--visual"] : []), `--join=ws://127.0.0.1:${port}`, `--name=${name}`, `--look=${i % 4}`, `--lag=${lags[i]}`);
  const hello = await take(p, "welcome");
  assert.equal(hello.id, i);
  assert.equal((await take(p, "playing")).party, i + 1);
  return p;
}
const states = party => Promise.all(party.map(p => ask(p, "state")));
function fresh(s) {
  assert.equal(s.flames, 7);
  assert.equal(s.stage, "find_aksel");
  assert.deepEqual(s.first, [0, [], []]);
  assert.deepEqual([s.seals, s.ring, s.pins], [[], [], []]);
  assert.ok(Object.values(s.chests).length && Object.values(s.chests).every(c => c[1] === 0));
}

async function replay(party, count) {
  for (const p of party) assert.equal((await take(p, "end")).party, count);
  send(party[0], "again");
  for (const p of party) {
    await take(p, "welcome");
    assert.equal((await take(p, "playing")).party, party.length);
  }
}
async function measure(p, lag) {
  const { stats: s } = await ask(p, "stats");
  report(p.name, { ...s, corrections_min: +(s.corrections * 60000 / s.ms).toFixed(2) });
  assert.ok(s.gaps && s.lag === lag);
  assert.equal(s.unreadable, 0);
  assert.equal(s.missing, 0);
  return s;
}

try {
  const host = launch("host", "host", "--server", `--port=${port}`, `--hold=${hold}`);
  await wait(() => host.ready, "starting host");
  assert.equal((await take(host, "empty")).empty, true);
  const party = [];
  for (const i of lags.keys()) party.push(await connect("Bot" + i, i));
  assert.equal((await take(host, "empty")).empty, false);
  await Promise.all(party.map(p => ask(p, "start")));
  const start = await ask(host, "start");
  assert.equal(start.players, 5);
  report("start", { ...start, rss: rss(host), seconds, hold });
  const began = performance.now();
  let nextReport = 60000;
  // These bots fight real enemies. If they use up their seven flames, keep playing together.
  const tour = async until => {
    while (performance.now() - began < until) {
      if (failure) throw failure;
      if (performance.now() - began >= nextReport) {
        report("playing", { elapsed_s: nextReport / 1000, rss: rss(host) });
        nextReport += 60000;
      }
      if (party[0].rows.some(row => "end" in row)) {
        await replay(party, 5);
        report("flames exhausted, played again", { players: 5 });
      }
      await sleep(100);
    }
  };
  await tour(seconds * 250);
  send(party[2], "drop");
  const back = await take(party[2], "welcome");
  assert.ok(back.rotated && back.id === 2);
  const resumed = await take(party[2], "playing");
  assert.equal(resumed.party, 5);
  assert.ok(host.resumed);
  report("resumed", { ...back, pause_ms: resumed.pause_ms });
  await tour(seconds * 1000);
  const { stats } = await ask(host, "stats");
  report("server", { ...stats, rss: rss(host), bytes_s: Math.round(stats.bytes * 1000 / stats.ms) });
  assert.ok(stats.ms >= seconds * 1000 && stats.ticks > 0);
  for (const [i, p] of party.entries()) assert.ok((await measure(p, lags[i])).distance > 1);
  const gone = party.pop();
  send(gone, "way");
  for (const p of party) assert.equal((await take(p, "way")).way, 4);
  send(gone, "leave");
  await wait(() => gone.closed, "permanent departure");
  for (const p of party) send(p, "still");
  for (const p of party) {
    const left = await take(p, "gone", (hold + 40) * 1000);
    assert.deepEqual(left, { gone: 4, roster: 4, muted: false, way: false });
  }
  if (party[0].rows.some(row => "end" in row)) await replay(party, 5);
  await ask(host, "pass");
  party.push(await connect("Late", 4));
  await sleep(4500); // let the opening seal finish moving
  const late = await states(party);
  assert.equal(late[4].threads, 2, "the late player built the thread ribbons");
  const shared = late[0].state;
  assert.equal(shared.stage, "pass");
  assert.ok(shared.flames < 7 && shared.flames > 0 && shared.pins.length && shared.seals.includes("eyrie"));
  assert.ok(shared.chests.chest_0[1] > 0 && shared.ring[0] === 1);
  assert.equal(shared.first[0], 1);
  assert.deepEqual(shared.first[2], [0]);
  for (const [i, row] of late.entries()) {
    assert.equal(row.roster, 5);
    assert.equal(row.private_order, i === 1);
    assert.deepEqual(row.state, shared);
  }
  report("late join matched", { flames: shared.flames, chests: Object.keys(shared.chests).length, seals: shared.seals, first: shared.first, pins: shared.pins.length });
  await measure(party[4], 140);
  send(host, "finish");
  await replay(party, 5);
  await sleep(1000);
  for (const row of await states(party)) fresh(row.state);
  report("played again", { players: 5 });
  send(host, "mark");
  assert.ok((await take(host, "marked")).marked > 0);
  for (const p of party) send(p, "leave");
  assert.equal((await take(host, "empty", (hold + 40) * 1000)).empty, true);
  const next = await connect("Next", 0);
  await sleep(1000);
  fresh((await ask(next, "state")).state);
  await measure(next, 20);
  send(next, "leave");
  send(host, "stop");
  await wait(() => children.every(p => p.closed), "shutdown");
  report(smoke ? "PASS smoke" : "PASS five", { seconds, hold });
} catch (error) {
  for (const p of children) console.error(p.name, p.tail.join("\n"));
  throw error;
}
