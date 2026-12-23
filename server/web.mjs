// Public front of a room: serves the web build and passes /ws on to the room server on loopback. No packages.
//   node server/web.mjs [--port=8080] [--bind=0.0.0.0] [--room-port=9080] [--dir=build/web] [--cert=PEM --key=PEM] [--origin=https://host]
import http from "node:http";
import https from "node:https";
import net from "node:net";
import { createReadStream, existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const opt = { port: "8080", bind: "0.0.0.0", "room-port": "9080", dir: path.join(root, "build/web"), cert: "", key: "", origin: "", guest: "" };
for (const a of process.argv.slice(2)) {
  const [, k, v] = a.match(/^--([^=]+)=(.*)$/) ?? [];
  if (!(k in opt)) { console.error(`unknown option ${a}`); process.exit(2); }
  opt[k] = v;
}
const MAX_PER_ADDRESS = 8, MAX_SOCKETS = 64, HANDSHAKE_BYTES = 8192;
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".wasm": "application/wasm", ".pck": "application/octet-stream", ".png": "image/png", ".svg": "image/svg+xml" };
const SECURITY = {
  "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
};

// Only files that are in the build directory at start can ever be served, so no request path touches the disk.

if (!existsSync(path.join(opt.dir, "index.html"))) { console.error(`no web build in ${opt.dir}; run tools/build.sh web`); process.exit(1); }
const files = new Map();
for (const name of readdirSync(opt.dir)) {
  if (opt.guest && !name.startsWith("index.")) continue;
  const type = TYPES[path.extname(name)];
  if (!type) continue;
  const full = path.join(opt.dir, name), s = statSync(full);
  const variants = { "": s.size };
  for (const [enc, ext] of [["br", ".br"], ["gzip", ".gz"]]) if (existsSync(full + ext)) variants[enc] = statSync(full + ext).size;
  files.set("/" + name, { full, type, variants, tag: `"${s.size.toString(36)}-${Math.floor(s.mtimeMs).toString(36)}"` });
}
files.set("/", files.get("/index.html"));

const allowed = (req) => {
  const from = req.headers.origin;
  if (!from) return false;
  if (opt.origin) return from === opt.origin;
  try { return new URL(from).host === req.headers.host; } catch { return false; }
};

function serve(req, res) {
  const url = (req.url ?? "/").split("?")[0];
  if (url === "/healthz") return res.writeHead(200, { "Content-Type": "text/plain" }).end("ok");
  if (req.method !== "GET" && req.method !== "HEAD") return res.writeHead(405, { Allow: "GET, HEAD" }).end();
  const f = files.get(url);
  if (!f) return res.writeHead(404, { "Content-Type": "text/plain", ...SECURITY }).end("Not here.");
  const accepts = String(req.headers["accept-encoding"] ?? "");
  const enc = ["br", "gzip"].find((e) => f.variants[e] && new RegExp(`\\b${e}\\b`).test(accepts)) ?? "";
  const head = { "Content-Type": f.type, "Cache-Control": "no-cache", ETag: f.tag, Vary: "Accept-Encoding", ...SECURITY };
  if (f.type.startsWith("text/html")) {
    // Browsers reject opener isolation over plain HTTP on Wi-Fi. Keep it on secure origins.
    if (req.socket.encrypted || ["127.0.0.1", "::1", "::ffff:127.0.0.1"].includes(req.socket.localAddress)) {
      head["Cross-Origin-Opener-Policy"] = "same-origin";
    }
    const ws = `${opt.cert ? "wss" : "ws"}://${String(req.headers.host).replace(/[^\w.:[\]-]/g, "")}`;
    head["Content-Security-Policy"] = `default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' ${ws} data: blob:; media-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`;
  }
  if (req.headers["if-none-match"] === f.tag) return res.writeHead(304, head).end();
  head["Content-Length"] = f.variants[enc];
  if (enc) head["Content-Encoding"] = enc;
  res.writeHead(200, head);
  if (req.method === "HEAD") return res.end();
  createReadStream(f.full + (enc === "br" ? ".br" : enc === "gzip" ? ".gz" : "")).on("error", () => res.destroy()).pipe(res);
}

const open = new Map();
let total = 0;
function upgrade(req, socket, head) {
  socket.on("error", () => socket.destroy());
  const refuse = (line) => socket.end(`HTTP/1.1 ${line}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`);
  const who = socket.remoteAddress ?? "?";
  if ((req.url ?? "").split("?")[0] !== "/ws") return refuse("404 Not Found");
  if (!allowed(req)) return refuse("403 Forbidden");
  if (total >= MAX_SOCKETS || (open.get(who) ?? 0) >= MAX_PER_ADDRESS) return refuse("429 Too Many Requests");
  const key = String(req.headers["sec-websocket-key"] ?? "");
  if (!/^[A-Za-z0-9+/]{22}==$/.test(key) || req.headers["sec-websocket-version"] !== "13" || head.length > HANDSHAKE_BYTES) return refuse("400 Bad Request");
  total++; open.set(who, (open.get(who) ?? 0) + 1);
  const room = net.connect(Number(opt["room-port"]), "127.0.0.1");
  room.setNoDelay(true); socket.setNoDelay(true); socket.setTimeout(0);
  // The handshake is rebuilt from the two fields that matter; nothing else from the client's request is passed on.
  room.write(`GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: ${key}\r\n\r\n`);
  if (head.length) room.write(head);
  let up = false, done = false;
  room.on("connect", () => (up = true));
  room.pipe(socket); socket.pipe(room);
  const finish = () => {
    if (done) return;
    done = true; total--;
    const left = open.get(who) - 1;
    left ? open.set(who, left) : open.delete(who);
    room.destroy(); socket.destroy();
  };
  room.on("error", () => { if (!up) refuse("502 Bad Gateway"); });
  room.on("close", () => setTimeout(finish, 50));
  socket.on("close", finish);
}

const secure = opt.cert && opt.key;
const server = secure ? https.createServer({ cert: readFileSync(opt.cert), key: readFileSync(opt.key) }, serve) : http.createServer(serve);
server.headersTimeout = 10_000;
server.requestTimeout = 30_000;
server.maxHeadersCount = 60;
server.on("upgrade", upgrade);
server.on("clientError", (_e, s) => s.destroy());
// A host lobby on this Mac can see that the LAN page is ready. No code, token or guest data here.
if (opt.guest) {
  const health = http.createServer((req, res) => {
    if (req.url !== "/healthz" || req.method !== "GET") return res.writeHead(404).end();
    res.writeHead(200, { "Content-Type": "text/plain" }).end("WHITEOUT " + opt.bind);
  });
  health.listen(Number(opt.port), "127.0.0.1");
}
server.listen(Number(opt.port), opt.bind, () => console.log(`WEB ${JSON.stringify({ port: server.address().port, tls: Boolean(secure), files: files.size })}`));
for (const s of ["SIGINT", "SIGTERM"]) process.on(s, () => process.exit(0));
