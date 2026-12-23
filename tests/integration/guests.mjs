// d=$(mktemp -d) && tests/integration/guest_export.sh "$d" && node tests/integration/guests.mjs "$d"
// Like browser.mjs, expects playwright-core on NODE_PATH. Use a private LAN with ports 8080 and 9080 free.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../../", import.meta.url));
const pw = createRequire(join(process.env.NODE_PATH ?? root, "x.js"))("playwright-core");
const dir = resolve(process.argv[2]);
const home = mkdtempSync(join(tmpdir(), "whiteout-guests-"));
const control = join(home, "host");
const marker = join(home, "Library/Application Support/Godot/app_userdata/WHITEOUT/lan-room");
const children = [], browsers = [], errors = [];
function launch(file, args) {
  const p = spawn(file, args, { cwd: root, env: { ...process.env, HOME: home } });
  p.log = "";
  children.push(p);
  for (const stream of [p.stdout, p.stderr]) stream.on("data", chunk => p.log += chunk);
  return p;
}
async function wait(condition, why, ms = 30000) {
  for (const end = Date.now() + ms; Date.now() < end; await sleep(100)) {
    if (children.some(p => p.exitCode !== null || p.signalCode)) throw Error("process exited during " + why);
    if (condition()) return;
  }
  throw Error("timeout waiting for " + why);
}
const shot = async (page, name) => page.screenshot({ path: join(dir, name + ".png"), scale: "css" });
const until = (page, test, timeout = 30000) => page.waitForFunction(test, null, { timeout });
async function guest(engine, link) {
  const phone = engine === "webkit";
  const browser = await pw[engine].launch(phone ? {} : { channel: "chrome", args: ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"] });
  browsers.push(browser);
  const page = await browser.newPage(phone ? {
    viewport: { width: 874, height: 402 }, deviceScaleFactor: 3, hasTouch: true, isMobile: true,
    userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1",
  } : { viewport: { width: 1280, height: 720 } });
  page.on("pageerror", e => errors.push(String(e)));
  page.on("console", m => { if (m.type() === "error" || /SCRIPT ERROR|USER ERROR/.test(m.text())) errors.push(m.text().slice(0, 250)); });
  // Observe only. The game makes every connection and sends every input.
  await page.addInitScript(() => {
    const seen = window.seen = { joins: [], closes: [], ticks: 0, movement: 0, welcomes: 0, pongs: 0 };
    window.WebSocket = class extends WebSocket {
      constructor(...args) {
        super(...args);
        this.addEventListener("close", e => {
          seen.closes.push([e.code, e.reason]);
          seen.pongs = 0;
        });
        this.addEventListener("message", e => {
          if (typeof e.data !== "string") return;
          const m = JSON.parse(e.data);
          if (m.t === "welcome") {
            seen.welcomes++;
            seen.id = m.id;
            seen.lobby = m.lobby;
          }
          if (m.t === "lobby") seen.lobby = m;
          if (m.t === "pong") seen.pongs++;
          if (m.t === "opening") seen.opening = true;
          if (m.t === "end") seen.end = [m.outcome, m.party.length];
          if (m.t === "err") seen.error = m.code;
          if (m.t === "s") {
            seen.ticks++;
            seen.start ??= m.me.slice(0, 3);
            seen.movement = Math.max(seen.movement, Math.hypot(...seen.start.map((n, i) => n - m.me[i])));
          }
        });
      }
      send(data) {
        if (typeof data === "string") {
          const m = JSON.parse(data);
          if (m.t === "join") seen.joins.push([m.room, m.name, m.look, Boolean(m.token)]);
          if (m.t === "act" && m.action === "skip") seen.skipped = true;
          if (m.t === "act" && m.action === "ready") seen.readied = true;
        }
        super.send(data);
      }
    };
  });
  await page.goto(link);
  await until(page, () => window.whiteoutPerf?.playable, 90000);
  await sleep(1500);
  assert.equal(await page.evaluate(() => seen.joins.length), 0);
  await shot(page, engine + "-name");
  const tap = (x, y) => phone ? page.touchscreen.tap(x, y) : page.mouse.click(x, y);
  const who = phone ? "Alva" : "Erik";
  const look = phone ? 1 : 2;
  await (phone ? tap(105, 154) : tap(174, 305));
  await sleep(350);
  await page.keyboard.type(who, { delay: 75 });
  await (phone ? tap(138, 202) : tap(330, 380));
  await shot(page, engine + "-chosen");
  await (phone ? tap(305, 309) : tap(489, 529));
  await until(page, () => seen.lobby?.open);
  assert.deepEqual(await page.evaluate(() => seen.joins), [[new URL(link).searchParams.get("room"), who, look, false]]);
  assert.equal(await page.evaluate(() => seen.id), look);
  await until(page, () => seen.pongs >= 2);
  await shot(page, engine + "-lobby");
  await (phone ? tap(816, 368) : tap(1168, 655));
  await until(page, () => seen.lobby.people.some(p => p[0] === seen.id && p[3]));
  console.log("ready", engine);
  return { page, tap, engine };
}
try {
  const app = launch(join(dir, "WHITEOUT.app/Contents/MacOS/WHITEOUT"), ["--headless", "--max-fps", "60", "--", "--host", "--bot", "--name=Host", "--control=" + control]);
  await wait(() => existsSync(marker), "Mac host");
  const [owner, code, address] = readFileSync(marker, "utf8").trim().split(" ");
  assert.equal(Number(owner), app.pid);
  const link = `http://${address}:8080/?room=${code}`;
  const launcher = launch("tools/play_together.sh", []);
  await wait(() => launcher.log.includes(link), "launcher", 840000);
  await wait(() => existsSync(control + ".link"), "lobby link");
  assert.equal(readFileSync(control + ".link", "utf8"), link);
  console.log("Mac lobby and launcher show the same link");
  const phone = await guest("webkit", link);
  const mac = await guest("chromium", link);
  const both = [phone, mac];
  for (const { page, tap, engine } of both) {
    await until(page, () => seen.opening && !seen.lobby.open);
    await sleep(1800);
    await shot(page, engine + "-opening");
    await tap(400, 200);
    await until(page, () => seen.skipped && seen.ticks > 5);
  }
  await wait(() => existsSync(control + ".opening"), "host opening");
  console.log("All three at the opening");
  for (const { page } of both) await page.keyboard.down("w");
  await sleep(3000);
  for (const { page } of both) {
    await page.keyboard.up("w");
    await until(page, () => seen.movement > 1);
  }
  await phone.page.reload();
  await until(phone.page, () => seen.id === 1 && seen.joins[0][3] && seen.ticks > 20, 90000);
  console.log("WebKit resumed its own seat after reload");
  // Chrome can keep a WebSocket tab running in the background. Stop its JS thread as well,
  // so the host really misses every ping until the device wakes up.
  const cdp = await mac.page.context().newCDPSession(mac.page);
  await cdp.send("Debugger.enable");
  await cdp.send("Network.enable");
  cdp.on("Network.webSocketFrameError", e => console.error("WebSocket", e.errorMessage));
  const paused = once(cdp, "Debugger.paused");
  // Pause between turns of the event loop, not in the middle of sending a frame.
  await cdp.send("Runtime.evaluate", { expression: "setTimeout(() => { debugger; }, 0)" });
  await paused;
  await cdp.send("Page.setWebLifecycleState", { state: "frozen" });
  await sleep(17000);
  await cdp.send("Page.setWebLifecycleState", { state: "active" });
  await cdp.send("Debugger.resume");
  await cdp.send("Debugger.disable");
  await until(mac.page, () => seen.welcomes === 2 && seen.id === 2 && seen.joins[1][3]);
  assert.ok(await mac.page.evaluate(() => seen.closes.some(([code, reason]) => code === 4002 && reason === "silent")));
  console.log("Chromium resumed after a suspended tab outlasted the server silence timeout");
  const start = Date.now();
  for (const key of ["w", "a", "s", "d", "w", "a"]) {
    for (const { page } of both) await page.keyboard.down(key);
    await sleep(3000);
    for (const { page } of both) await page.keyboard.up(key);
    await sleep(7000);
  }
  assert.ok(Date.now() - start >= 60000);
  for (const { page, engine } of both) {
    await until(page, () => seen.movement > 1 && seen.ticks > 100 && !seen.lobby.open && seen.lobby.people.length === 3);
    await shot(page, engine + "-play");
  }
  writeFileSync(control, "finish");
  await wait(() => existsSync(control + ".ending"), "host ending");
  for (const { page, engine } of both) {
    await until(page, () => seen.end);
    assert.deepEqual(await page.evaluate(() => seen.end), ["lost", 3]);
    await sleep(1500);
    await shot(page, engine + "-ending");
  }
  assert.deepEqual(errors, []);
  assert.ok(children.every(p => !p.log.includes("SCRIPT ERROR")));
  console.log("PASS exported Mac host and two browser guests played a minute and received the same ending");
} catch (e) {
  console.error(errors, children.map(p => p.log.slice(-600)));
  for (const browser of browsers) for (const c of browser.contexts()) for (const p of c.pages()) {
    console.error(await p.evaluate(() => window.seen).catch(() => null));
    await shot(p, browser.browserType().name() + "-failure").catch(() => {});
  }
  throw e;
} finally {
  for (const browser of browsers) await browser.close();
  for (const p of children.reverse()) if (p.exitCode === null && !p.signalCode) {
    const done = once(p, "exit"); p.kill("SIGTERM"); await done;
  }
  rmSync(home, { recursive: true, force: true });
}
