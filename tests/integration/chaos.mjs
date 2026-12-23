// node tests/integration/chaos.mjs 77 218 901
// Some GDScript errors do not change the process exit code. Check both streams.
import {spawn} from "node:child_process";
import {createInterface} from "node:readline";
import {fileURLToPath} from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const seeds = process.argv.slice(2);
const suites = new Map([["--wrong-order", "wrong_order"], ["--reading", "reading"], ["--last-page", "last_page"]]);
const suite = suites.get(seeds[0]) ?? "chaos";
if (suite !== "chaos") seeds.shift();
for (const seed of seeds.length ? seeds : ["77"]) {
  if (!/^\d{1,9}$/.test(seed)) throw Error("Expected numeric seeds");
  const child = spawn("tools/godot.sh", ["--headless", "--path", "game", "--max-fps", "60",
    "-s", `../tests/integration/${suite}.gd`, "--", "--bot", "--seed=" + seed], {cwd: root});
  let error = false, pass = false;
  const timer = setTimeout(() => {
    console.error("FAIL timeout seed", seed);
    child.kill("SIGKILL");
  }, 18 * 60 * 1000);
  const stop = () => child.kill("SIGKILL");
  process.once("exit", stop);
  for (const stream of [child.stdout, child.stderr]) {
    createInterface({input: stream}).on("line", line => {
      console.log(line);
      if (line.startsWith("PASS chaos seed=" + seed + " ")) pass = true;
      if (!error && /SCRIPT ERROR|^ERROR:|^FAIL|Invalid polygon data/.test(line)) {
        error = true;
        // Leave time for the script backtrace, but never run past a failure.
        setTimeout(stop, 250).unref();
      }
    });
  }
  const code = await new Promise(resolve => child.on("close", resolve));
  process.off("exit", stop);
  clearTimeout(timer);
  if (code !== 0 || error || !pass) {
    console.error("FAIL chaos seed", seed, "exit", code);
    process.exit(1);
  }
}
