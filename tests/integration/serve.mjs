// timeout 900 node tests/integration/serve.mjs   (Mac, private network, free ports 8080 and 9080)
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtempSync, rmSync } from "node:fs";
import { connect } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const home = mkdtempSync(join(tmpdir(), "whiteout-serve-"));
const start = (...args) => {
  const child = spawn("tools/play_together.sh", args, { cwd: root, env: { ...process.env, HOME: home } });
  child.log = "";
  for (const stream of [child.stdout, child.stderr]) stream.on("data", chunk => child.log += chunk);
  return child;
};
const free = port => new Promise(resolve => {
  const socket = connect(port, "127.0.0.1");
  socket.once("connect", () => { socket.destroy(); resolve(false); });
  socket.once("error", err => resolve(err.code === "ECONNREFUSED"));
});
let host;
try {
  assert.ok(await free(9080) && await free(8080), "needs both ports free");
  const missing = start();
  assert.equal((await once(missing, "exit"))[0], 1);
  assert.match(missing.log, /Host for friends/);
  host = start("--room=ICE42");
  let link;
  for (let i = 0; i < 8400 && host.exitCode === null; i++) {
    link = host.log.match(/http:\/\/([\d.]+):8080\/\?room=ICE42/)?.[0];
    if (link) break;
    await sleep(100);
  }
  assert.ok(link && !link.includes("127.0.0.1"), host.log);
  assert.match(host.log, /package audit: .* 0 found; server files packed: none/);
  assert.equal((await fetch(link)).status, 200);
  assert.equal((await fetch(new URL("/silent_relay.json", link))).status, 404);
  assert.equal(await free(9080), false);
  assert.equal(await free(8080), false);
  const closed = once(host, "exit");
  host.kill("SIGINT");
  assert.equal((await closed)[0], 0);
  assert.ok(await free(9080) && await free(8080), "stopped both owned listeners");
  console.log("PASS missing host, checked web package, headless room, private files and Ctrl-C");
} finally {
  if (host?.exitCode === null) host.kill("SIGTERM");
  rmSync(home, { recursive: true, force: true });
}
