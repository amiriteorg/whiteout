// timeout 900 node tests/integration/share.mjs   after tools/build.sh macos and tools/build.sh web
// This is the ordinary Mac app, with no test driver.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const home = mkdtempSync(join(tmpdir(), "whiteout-share-"));
const marker = join(home, "Library/Application Support/Godot/app_userdata/WHITEOUT/lan-room");
const options = { cwd: root, env: { ...process.env, HOME: home } };
const app = spawn("build/macos/Whiteout.app/Contents/MacOS/WHITEOUT", ["--headless", "--", "--host", "--bot"], options);
let launcher;
try {
  for (let i = 0; i < 250 && !existsSync(marker) && app.exitCode === null; i++) await sleep(100);
  assert.ok(existsSync(marker), "Mac host announced its lobby to the local launcher");
  const [owner, code, address] = readFileSync(marker, "utf8").trim().split(" ");
  assert.equal(Number(owner), app.pid);
  const link = `http://${address}:8080/?room=${code}`;
  launcher = spawn("tools/play_together.sh", [], options);
  let log = "";
  for (const stream of [launcher.stdout, launcher.stderr]) stream.on("data", chunk => log += chunk);
  for (let i = 0; i < 8400 && !log.includes(link) && launcher.exitCode === null; i++) await sleep(100);
  assert.ok(log.includes(link), log);
  assert.equal((await fetch(link)).status, 200);
  assert.equal(await (await fetch("http://127.0.0.1:8080/healthz")).text(), "WHITEOUT " + address);
  const closed = once(launcher, "exit");
  launcher.kill("SIGINT");
  assert.equal((await closed)[0], 0);
  await assert.rejects(fetch(link));
  const game = new WebSocket("ws://127.0.0.1:9080");
  await once(game, "open");
  game.send(JSON.stringify({ v: 1, t: "join", room: code, build: "0.2.0", name: "Player" }));
  const welcome = JSON.parse((await once(game, "message"))[0].data);
  assert.ok(welcome.t === "welcome" && welcome.id === 1 && welcome.lobby.open);
  game.close();
  console.log("PASS exported Mac host retained its own seat and accepted another after Ctrl-C");
} finally {
  if (launcher?.exitCode === null) launcher.kill("SIGTERM");
  app.kill("SIGTERM");
  if (app.exitCode === null && app.signalCode === null) await once(app, "exit");
  rmSync(home, { recursive: true, force: true });
}
