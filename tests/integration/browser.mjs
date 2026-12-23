// Loads the exported page in a real browser engine, joins a real room through the public front, and plays.
//   node tests/integration/browser.mjs chromium|webkit|firefox [--phone] [--shots=DIR] [--seconds=20] [--host=LAN ADDRESS]
// Needs playwright-core somewhere Node can find it (NODE_PATH works); it is a test tool, not a dependency of the game.
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { copyFileSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const pw = createRequire(path.join(process.env.NODE_PATH ?? root, "x.js"))("playwright-core");
const engine = process.argv[2] ?? "chromium", phone = process.argv.includes("--phone");
const arg = (k, d) => process.argv.find((a) => a.startsWith(`--${k}=`))?.split("=")[1] ?? d;
const shots = arg("shots", ""), seconds = Number(arg("seconds", "20")), HOST = arg("host", "127.0.0.1"), WEB = 18080, ROOM = 19081;
if (shots) mkdirSync(shots, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let failures = 0;
const check = (ok, what, detail = "") => { if (!ok) failures++; console.log(`${ok ? "  ok  " : " FAIL "} ${what}${detail !== "" ? `  (${detail})` : ""}`); };

// The page carries the stamp of the game it was built from, and a room without the same one turns it away.
const game = process.env.GAME ?? path.join(root, "game"), stamp = path.join(game, "public_content/build.json"), lent = !existsSync(stamp);
if (lent) copyFileSync(path.join(root, "build/web/build.json"), stamp);
process.on("exit", () => lent && rmSync(stamp, { force: true }));
const kids = [
  spawn(path.join(root, "tools/godot.sh"), ["--headless", "--path", game, "--", "--server", `--port=${ROOM}`, "--room=WEB123"]),
  spawn(process.execPath, [path.join(root, "server/web.mjs"), `--port=${WEB}`, `--room-port=${ROOM}`, `--bind=${HOST}`]),
];
let log = "";
for (const k of kids) for (const s of [k.stdout, k.stderr]) s.on("data", (d) => (log += d));
process.on("exit", () => kids.forEach((k) => k.kill("SIGKILL")));
for (let i = 0; i < 300 && !(log.includes("READY") && log.includes("WEB ")); i++) await sleep(100);
check(log.includes("READY") && log.includes("WEB "), "room and web servers start");

const browser = await pw[engine].launch(engine === "chromium" ? { channel: "chrome", args: ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"] } : {});
const context = await browser.newContext(phone
  ? { viewport: { width: 874, height: 402 }, deviceScaleFactor: 3, hasTouch: true, ...(engine === "firefox" ? {} : { isMobile: true }), userAgent: engine === "webkit" ? "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1" : undefined }
  : { viewport: { width: 1280, height: 720 } });
const errors = [];
const open = async (query) => {
  const page = await context.newPage();
  await page.addInitScript(() => {
    window.WebSocket = class extends WebSocket {
      constructor(...args) {
        super(...args);
        window.firstSocketAfterDraw ??= Boolean(window.whiteoutPerf?.playable);
      }
    };
  });
  page.on("console", (m) => { if (m.type() === "error" || /SCRIPT ERROR|USER ERROR/.test(m.text())) errors.push(m.text().slice(0, 300)); else if (/^perf /.test(m.text())) console.log("       " + m.text()); });
  page.on("pageerror", (e) => errors.push(String(e).slice(0, 300)));
  await page.goto(`http://${HOST}:${WEB}/${query}`);
  await page.waitForFunction(() => window.whiteoutPerf?.playable > 0, null, { timeout: 90_000 });
  return page;
};
const shot = (page, name) => shots && page.screenshot({ path: path.join(shots, `${engine}${phone ? "_phone" : ""}_${name}.png`) });

const title = await open("");
const t = await title.evaluate(() => ({ ...window.whiteoutPerf, secure: isSecureContext, gl: (() => { const g = document.createElement("canvas").getContext("webgl2"); const e = g?.getExtension("WEBGL_debug_renderer_info"); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : "?"; })() }));
check(true, "the title screen appears", `loaded ${(t.loaded / 1000).toFixed(1)} s, first frame ${(t.playable / 1000).toFixed(1)} s from ${HOST}, secure context ${t.secure}, ${t.gl}`);
await sleep(2500);
await shot(title, "title");
await title.close();

const page = await open("?room=WEB123&bot=1&name=Tester&print-perf=1");
for (let i = 0; i < 100 && !log.includes("join seat=0"); i++) await sleep(100);
check(log.includes("join seat=0"), "the page joins the room through the proxy");
check(await page.evaluate(() => window.firstSocketAfterDraw), "the first draw cannot consume the host's join timeout");
await sleep(3000);
await shot(page, "play_a");
const fps = await page.evaluate((ms) => new Promise((done) => { const from = performance.now(), gaps = []; let last = from; const f = (now) => { gaps.push(now - last); last = now; now - from < ms ? requestAnimationFrame(f) : done(gaps.sort((a, b) => a - b)); }; requestAnimationFrame(f); }), seconds * 1000);
check(fps.length > 0, "frames", `${(fps.length / seconds).toFixed(0)} fps, p50 ${fps[fps.length >> 1].toFixed(1)} ms, p95 ${fps[Math.floor(fps.length * 0.95)].toFixed(1)} ms, worst ${fps.at(-1).toFixed(0)} ms over ${seconds} s`);
await shot(page, "play_b");
await page.reload();
await page.waitForFunction(() => window.whiteoutPerf?.playable > 0, null, { timeout: 90_000 });
for (let i = 0; i < 100 && !log.includes("resumed=true"); i++) await sleep(100);
check(log.includes("join seat=0 resumed=true"), "a reload returns to the same seat");
check(await page.evaluate(() => window.firstSocketAfterDraw), "a reload waits for the first draw too");
await sleep(1500);
await shot(page, "resumed");
check(errors.length === 0, "no errors in the page", [...new Set(errors)].slice(0, 4).join(" | "));

const refused = await fetch(`http://${HOST}:${WEB}/../server_content/cases/silent_relay.json`).then((r) => r.status);
check(refused === 404, "the case file is not served", refused);
const ws = new WebSocket(`ws://${HOST}:${WEB}/ws`);
check(await new Promise((r) => { ws.onopen = () => r(false); ws.onerror = () => r(true); }), "a socket without this site's origin is refused");
await browser.close();
console.log(`${failures ? "FAIL" : "PASS"} ${engine}${phone ? " (phone layout)" : ""}: ${failures} failures`);
if (failures) console.log(log.split("\n").slice(-15).join("\n"));
process.exit(failures ? 1 : 0);
