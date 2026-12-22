// Two complete copies of the game: one hosts for friends, the other joins with nothing but the eight-letter code.
// Usage: node tests/integration/join.mjs            needs a private network address (Wi-Fi or cable) and port 9080 free
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let checks = 0, failures = 0;
const check = (ok, what, detail = "") => {
  checks++;
  if (!ok) failures++;
  console.log(`${ok ? "  ok  " : " FAIL "} ${what}${detail !== "" ? `  (${detail})` : ""}`);
};
const running = [];
const app = (...args) => {
  const p = spawn(path.join(root, "tools/godot.sh"), ["--headless", "--path", path.join(root, "game"), "--", "--print-perf", ...args], { stdio: ["ignore", "pipe", "pipe"] });
  p.log = "";
  p.stdout.on("data", (d) => (p.log += d));
  p.stderr.on("data", (d) => (p.log += d));
  running.push(p);
  return p;
};
process.on("exit", () => running.forEach((p) => p.kill("SIGKILL")));
const until = async (p, pattern, ms) => {
  for (const end = Date.now() + ms; Date.now() < end; await sleep(50)) {
    const hit = p.log.match(pattern);
    if (hit) return hit;
  }
  return null;
};
const perf = (p) => p.log.split("\n").filter((l) => l.startsWith("perf ")).map((l) => JSON.parse(l.slice(5))).at(-1);

const host = app("--host", "--name=Anna", "--look=1", "--bot");
const code = (await until(host, /hosting room ([A-Z2-9]{8})/, 30000))?.[1];
check(!!code, "the host opens a room and gets a code");
if (code) {
  const wrong = app("--join", `--room=${code.slice(0, 7)}${code[7] === "A" ? "B" : "A"}`, "--name=Eve");
  const friend = app("--join", `--room=${code}`, "--name=Bo", "--look=2", "--bot");
  check(!!(await until(host, /join seat=1 resumed=false players=2/, 30000)), "a friend gets in with the code alone");
  await until(friend, /"others":\[\[0,/, 25000);
  await until(host, /"others":\[\[1,/, 25000);
  const [a, b] = [perf(host), perf(friend)];
  check(b?.others?.[0]?.[1] === "tracker", "the friend sees the host as the person they chose", JSON.stringify(b?.others));
  check(a?.others?.[0]?.[1] === "courier", "and the host sees the friend", JSON.stringify(a?.others));
  check(!/players=3/.test(host.log), "a wrong code lets nobody in");
  wrong.kill("SIGKILL");
  friend.kill("SIGKILL");
  check(!!(await until(host, /drop seat=1/, 20000)), "the host notices when the friend's game is closed");
  const back = app("--join", `--room=${code}`, "--name=Bo", "--look=2");
  check(!!(await until(host, /join seat=\d resumed=\w+ players=2/, 30000)), "and the friend can come back");
  await sleep(500);
  for (const [who, p] of [["host", host], ["friend", friend], ["returning friend", back]])
    check(!/SCRIPT ERROR/.test(p.log), `no script errors at the ${who}`, p.log.match(/SCRIPT ERROR.*/)?.[0] ?? "");
}
console.log(`${failures ? "FAIL" : "PASS"} ${checks} checks, ${failures} failures`);
process.exit(failures ? 1 : 0);
