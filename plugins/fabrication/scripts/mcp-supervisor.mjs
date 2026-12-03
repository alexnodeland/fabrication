#!/usr/bin/env node
// Runs an MCP server over stdio as a child, and holds the client's stdio for life, so the server can be restarted
// (to load a new release) without the client reconnecting. Standard library only.
//
//   node mcp-supervisor.mjs [--name NAME] [--state-dir DIR] [--drain-ms N] [--init-timeout-ms N] [--grace-ms N]
//                           [--backoff-ms N] [--backoff-max-ms N] [--retries N] -- COMMAND [ARGS...]
//
// In normal operation it passes newline-delimited JSON-RPC both ways, line for line and unchanged, with one
// exception: the server's answer to the client's `initialize` declares `listChanged` on its tools, prompts and
// resources, because the supervisor itself sends those notifications. The child gets the supervisor's
// environment unchanged.
//
// SIGHUP restarts the server, make-before-break:
//   1. a new child starts beside the old one, which keeps serving; the client's recorded `initialize` is replayed
//      to it under an id of the supervisor's own, its answer is kept from the client, and the client's
//      `notifications/initialized` follows;
//   2. once it has answered, new client requests are held, and the calls in flight on the old child get up to
//      --drain-ms to finish; any still running then are answered with an error that says their outcome is unknown;
//   3. the new child takes over: the held requests go to it, the old one is stopped (stdin closed, then SIGTERM,
//      then SIGKILL to its process group, --grace-ms apart), and the client gets notifications/tools/list_changed,
//      and prompts/ and resources/list_changed when the server declared them, so it fetches the lists again.
// If the new child fails to start or to initialize, it is stopped and the old one keeps serving; the supervisor
// tries again --retries times, with backoff.
//
// If the child dies on its own, its calls in flight get an error, and a new one is started with the same replay,
// with backoff, for as long as it takes; until it answers, requests are held while a start is under way and
// refused with an error between tries. Until the server first answers `initialize`, the supervisor exits with it
// instead, so the client sees the failure as it would without the supervisor. After that it never exits while the
// client is connected: only on stdin's end, SIGTERM or SIGINT.
//
// It writes its state, with its pid, to DIR/NAME-PID.json (DIR: --state-dir, else the temporary directory's
// fabrication-mcp-UID), after its signal handlers are installed, and removes it on exit. Logs go to stderr only:
// stdout is the protocol.

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const DEFAULTS = {
  name: "server",
  "state-dir": "",
  // Longer than the longest wait in bambu-studio-mcp (a slice: 10 minutes), so a call is cut off only if it hangs.
  "drain-ms": 660_000,
  // npx may have to download the package first.
  "init-timeout-ms": 120_000,
  "grace-ms": 3_000,
  "backoff-ms": 1_000,
  "backoff-max-ms": 30_000,
  retries: 3,
};
// A server that served this long before it died starts again without waiting.
const STABLE_MS = 60_000;
const ERROR_CODE = -32000;

function usage(problem) {
  process.stderr.write(
    `mcp-supervisor: ${problem}\n` +
      "usage: node mcp-supervisor.mjs [--name NAME] [--state-dir DIR] [--drain-ms N] [--init-timeout-ms N] " +
      "[--grace-ms N] [--backoff-ms N] [--backoff-max-ms N] [--retries N] -- COMMAND [ARGS...]\n",
  );
  process.exit(2);
}

function parseArgs(argv) {
  const opts = { ...DEFAULTS };
  let i = 0;
  for (; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--") {
      i++;
      break;
    }
    const m = /^--([a-z-]+)(?:=(.*))?$/.exec(arg);
    if (!m || !(m[1] in DEFAULTS)) usage(`unknown option ${arg}`);
    const value = m[2] ?? argv[++i];
    if (value === undefined) usage(`${arg} needs a value`);
    if (typeof DEFAULTS[m[1]] === "number") {
      const n = Number(value);
      if (!Number.isFinite(n) || n < 0) usage(`${arg} must be a number, not ${value}`);
      opts[m[1]] = n;
    } else {
      opts[m[1]] = value;
    }
  }
  const command = argv.slice(i);
  if (command.length === 0) usage("no server command after --");
  return { opts, command };
}

const { opts, command } = parseArgs(process.argv.slice(2));
const NAME = opts.name;
const stateDir = opts["state-dir"] || path.join(os.tmpdir(), `fabrication-mcp-${process.getuid?.() ?? "user"}`);
const statePath = path.join(stateDir, `${NAME}-${process.pid}.json`);
const startedAt = Date.now();

const log = (msg) => process.stderr.write(`mcp-supervisor[${NAME}]: ${msg}\n`);
const secs = (ms) => `${Math.round(ms / 100) / 10} s`;
const iso = (t) => new Date(t).toISOString();
const key = (id) => JSON.stringify(id);

// ---- the supervisor's state -------------------------------------------------------------------------------------

let current = null; // the child that serves
let candidate = null; // a new child, starting or initialized, before it takes over
const retiring = new Set(); // old children being stopped
let queue = []; // client messages held while no child can take them
let holding = false; // true while the old child drains, before the swap
let drainTimer = null;
let retryTimer = null;
let clientInit = null; // the client's initialize request: { id, params }
let initResult = null; // the result the client got for it (with listChanged declared)
let initializedLine = null; // the client's notifications/initialized, to replay
let everInitialized = false;
let restartDeferred = false; // a restart asked for before the client initialized
let restartAgain = false; // a restart asked for while one was under way
let attempt = 0; // failed starts since the last restart was asked for, while an old child serves
let streak = 0; // crashes and failed starts in a row, for the backoff
let lastError = null;
let spawned = 0;
let shuttingDown = false;
let exitCode = 0;
let stateWarned = false;
const stats = { requested: 0, done: 0, failed: 0 };

// ---- lines in, lines out ----------------------------------------------------------------------------------------

/** Calls onLine for each newline-terminated line of a stream, without its newline. Lines can be megabytes. */
function readLines(stream, onLine, onEnd) {
  let pieces = [];
  stream.setEncoding("utf8");
  stream.on("data", (chunk) => {
    let start = 0;
    let nl;
    while ((nl = chunk.indexOf("\n", start)) !== -1) {
      pieces.push(chunk.slice(start, nl));
      let line = pieces.join("");
      pieces = [];
      start = nl + 1;
      if (line.endsWith("\r")) line = line.slice(0, -1);
      if (line.trim() !== "") onLine(line);
    }
    if (start < chunk.length) pieces.push(chunk.slice(start));
  });
  stream.on("end", () => {
    const rest = pieces.join("");
    pieces = [];
    if (rest.trim() !== "") onLine(rest);
    onEnd();
  });
  stream.on("error", (e) => log(`reading: ${e.message}`));
}

function parse(line) {
  try {
    return JSON.parse(line);
  } catch {
    return undefined;
  }
}

/** "request", "notification", "response", or "other" (a batch, or anything else). */
function kind(msg) {
  if (msg === null || typeof msg !== "object" || Array.isArray(msg)) return "other";
  if (typeof msg.method === "string") return msg.id === undefined ? "notification" : "request";
  if (msg.id !== undefined && ("result" in msg || "error" in msg)) return "response";
  return "other";
}

function toClient(line) {
  process.stdout.write(`${line}\n`);
}

function toChild(child, line) {
  if (!child.exited && child.proc.stdin.writable) child.proc.stdin.write(`${line}\n`);
}

function errorLine(id, message) {
  return JSON.stringify({ jsonrpc: "2.0", id, error: { code: ERROR_CODE, message } });
}

function unknownOutcome(req, what) {
  const tail =
    req.method === "tools/call"
      ? "Its outcome is unknown: check the current state before repeating anything that changes it."
      : "Try it again.";
  return `The ${NAME} server ${what} during this ${req.method} call. ${tail}`;
}

// ---- children ---------------------------------------------------------------------------------------------------

function startChild() {
  const proc = spawn(command[0], command.slice(1), {
    stdio: ["pipe", "pipe", "pipe"],
    env: process.env,
    // Its own process group, so stopping it reaches what it runs (npx runs the server as its own child).
    detached: true,
  });
  const child = {
    gen: ++spawned,
    proc,
    pid: proc.pid,
    startedAt: Date.now(),
    inFlight: new Map(), // client requests it owes an answer: key(id) -> { id, method }
    serverRequests: new Set(), // its requests to the client, awaiting the client's answer
    replayId: null,
    initialized: false,
    serverInfo: null,
    stderrTail: "",
    exited: false,
    stopping: false,
    timers: [],
  };
  proc.on("error", (e) => {
    // Only a failed spawn ends it; a failed kill leaves it running.
    if (proc.pid === undefined) childGone(child, null, null, e);
    else log(`the server (pid ${proc.pid}): ${e.message}`);
  });
  // "close", not "exit": its last lines on stdout are read by then.
  proc.on("close", (code, signal) => childGone(child, code, signal, null));
  proc.stdin.on("error", (e) => {
    if (!child.exited && !child.stopping) log(`writing to the server (pid ${child.pid}): ${e.message}`);
  });
  proc.stderr.on("data", (b) => {
    process.stderr.write(b);
    child.stderrTail = (child.stderrTail + b.toString()).slice(-1000);
  });
  readLines(
    proc.stdout,
    (line) => fromChild(child, line),
    () => {},
  );
  return child;
}

function signalChild(child, sig) {
  if (!child.pid) return;
  try {
    process.kill(-child.pid, sig);
  } catch {
    try {
      child.proc.kill(sig);
    } catch {
      // already gone
    }
  }
}

/** Stops a child: stdin closed, then SIGTERM, then SIGKILL, --grace-ms apart. `now` sends SIGTERM at once. */
function stopChild(child, why, now = false) {
  if (child.exited) return;
  if (!child.stopping) {
    child.stopping = true;
    log(`stopping the server (pid ${child.pid}): ${why}`);
    try {
      child.proc.stdin.end();
    } catch {
      // already closed
    }
    child.timers.push(
      setTimeout(() => {
        signalChild(child, "SIGTERM");
        child.timers.push(setTimeout(() => signalChild(child, "SIGKILL"), opts["grace-ms"]));
      }, opts["grace-ms"]),
    );
  }
  if (now) signalChild(child, "SIGTERM");
}

function childGone(child, code, signal, err) {
  if (child.exited) return;
  child.exited = true;
  for (const t of child.timers) clearTimeout(t);
  // Whatever it started in its process group goes with it.
  signalChild(child, "SIGTERM");
  retiring.delete(child);
  const how = err ? err.message : signal ? `signal ${signal}` : `exit code ${code}`;
  if (shuttingDown) return maybeExit();
  if (child === candidate) {
    const tail = child.stderrTail.trim().split("\n").slice(-3).join(" / ");
    return candidateFailed(child, `it exited (${how}) before it took over${tail ? `: ${tail}` : ""}`);
  }
  if (child !== current) return; // a retired child, done
  current = null;
  if (!everInitialized) {
    log(`the server exited (${how}) before it answered initialize; exiting with it`);
    exitCode = code ?? (err ? 127 : 1);
    return shutdown("the server could not start", false);
  }
  const lost = [...child.inFlight.values()];
  child.inFlight.clear();
  for (const req of lost) toClient(errorLine(req.id, unknownOutcome(req, `exited (${how})`)));
  lastError = `it exited (${how})`;
  const served = Date.now() - child.startedAt;
  if (served >= STABLE_MS) streak = 0;
  if (holding && candidate?.initialized) return swap(candidate, null);
  if (candidate) {
    log(`the server (pid ${child.pid}) exited (${how}); the new one (pid ${candidate.pid}) is starting`);
    return writeState();
  }
  const delay = backoff();
  log(`the server (pid ${child.pid}) exited (${how}); starting it again in ${secs(delay)}`);
  scheduleStart(delay);
}

function backoff() {
  const delay = Math.min(opts["backoff-ms"] * 2 ** streak, opts["backoff-max-ms"]);
  streak += 1;
  return delay;
}

function scheduleStart(delay) {
  clearTimeout(retryTimer);
  retryTimer = setTimeout(() => {
    retryTimer = null;
    startCandidate();
  }, delay);
  writeState();
}

// ---- the client's messages --------------------------------------------------------------------------------------

function fromClient(line) {
  const msg = parse(line);
  const k = kind(msg);
  if (k === "response") {
    // An answer to the server's own request: back to the child that asked.
    const owner = [current, candidate, ...retiring].find((c) => c?.serverRequests.delete(key(msg.id)));
    const target = owner ?? current;
    if (target) toChild(target, line);
    return;
  }
  if (k === "request" && msg.method === "initialize") clientInit = { id: msg.id, params: msg.params };
  if (k === "notification" && msg.method === "notifications/initialized") initializedLine = line;
  if (k === "notification" && msg.method === "notifications/cancelled" && cancel(msg, line)) return;
  route({ line, msg, k });
}

function route(item) {
  if (current && !holding) {
    if (item.k === "request") current.inFlight.set(key(item.msg.id), { id: item.msg.id, method: item.msg.method });
    toChild(current, item.line);
  } else if (holding || candidate) {
    queue.push(item);
  } else if (item.k === "request") {
    toClient(errorLine(item.msg.id, notRunning()));
  }
}

function notRunning() {
  const when = retryTimer ? "it is being started again" : "it is being started";
  return `The ${NAME} server is not running (${lastError ?? "it stopped"}); ${when}. Try again in a few seconds.`;
}

/** A cancellation goes to the child running the request, or removes it from the queue. */
function cancel(msg, line) {
  const id = msg.params?.requestId;
  if (id === undefined) return false;
  const queued = queue.findIndex((it) => it.k === "request" && key(it.msg.id) === key(id));
  if (queued !== -1) {
    queue.splice(queued, 1);
    return true;
  }
  for (const c of [current, ...retiring]) {
    if (c?.inFlight.delete(key(id))) {
      toChild(c, line);
      afterAnswer(c);
      return true;
    }
  }
  return false;
}

function flushQueue() {
  const items = queue;
  queue = [];
  for (const item of items) route(item);
}

function rejectQueue() {
  const items = queue;
  queue = [];
  for (const item of items) if (item.k === "request") toClient(errorLine(item.msg.id, notRunning()));
}

// ---- the children's messages ------------------------------------------------------------------------------------

function fromChild(child, line) {
  const msg = parse(line);
  if (msg === undefined) {
    log(`dropped a line from the server (pid ${child.pid}) that isn't JSON: ${line.slice(0, 200)}`);
    return;
  }
  const k = kind(msg);
  if (k === "response") {
    if (child.replayId !== null && msg.id === child.replayId) return replayAnswered(child, msg);
    const req = child.inFlight.get(key(msg.id));
    if (!req) {
      log(`dropped an answer from the server (pid ${child.pid}) to ${key(msg.id)}: nothing waits for it`);
      return;
    }
    child.inFlight.delete(key(msg.id));
    toClient(req.method === "initialize" && msg.result ? firstInitialized(child, msg, line) : line);
    afterAnswer(child);
    return;
  }
  if (child.stopping) return; // a stopped child's notifications and requests are late news
  if (k === "request") child.serverRequests.add(key(msg.id));
  toClient(line);
}

/** The server's answer to the client's own initialize: recorded, and listChanged declared. */
function firstInitialized(child, msg, line) {
  let changed = false;
  const caps = msg.result.capabilities;
  if (caps && typeof caps === "object") {
    for (const name of ["tools", "prompts", "resources"]) {
      if (caps[name] && typeof caps[name] === "object" && caps[name].listChanged !== true) {
        caps[name].listChanged = true;
        changed = true;
      }
    }
  }
  initResult = msg.result;
  child.serverInfo = msg.result.serverInfo ?? null;
  child.initialized = true;
  everInitialized = true;
  log(`serving ${describe(child)}`);
  writeState();
  if (restartDeferred) {
    restartDeferred = false;
    setImmediate(() => beginRestart("asked for before the client initialized"));
  }
  return changed ? JSON.stringify(msg) : line;
}

function describe(child) {
  const info = child.serverInfo;
  const what = info ? `${info.name ?? "?"} ${info.version ?? "?"}` : "the server";
  return `${what} (pid ${child.pid})`;
}

// ---- restarts ---------------------------------------------------------------------------------------------------

function requestRestart(why) {
  if (shuttingDown) return;
  stats.requested += 1;
  if (!everInitialized) {
    restartDeferred = true;
    log(`restart asked for (${why}) before the client initialized; it runs once the client has`);
    return writeState();
  }
  if (candidate || holding) {
    restartAgain = true;
    log(`restart asked for (${why}) while one is under way; another follows it`);
    return writeState();
  }
  attempt = 0;
  beginRestart(why);
}

function beginRestart(why) {
  clearTimeout(retryTimer);
  retryTimer = null;
  log(`restart asked for (${why}): starting a new server${current ? ` beside pid ${current.pid}` : ""}`);
  startCandidate();
}

/** Starts a new child and replays the client's initialize to it. */
function startCandidate() {
  const child = startChild();
  candidate = child;
  if (clientInit === null) {
    // Nothing to replay: the client hasn't initialized.
    child.initialized = true;
    setImmediate(() => child === candidate && beginSwap(child));
    return;
  }
  child.replayId = `mcp-supervisor:initialize:${child.gen}`;
  // Ask for the protocol version the session speaks, which the first server may have negotiated down.
  const params = { ...clientInit.params };
  if (initResult?.protocolVersion) params.protocolVersion = initResult.protocolVersion;
  toChild(child, JSON.stringify({ jsonrpc: "2.0", id: child.replayId, method: "initialize", params }));
  child.timers.push(
    setTimeout(
      () => candidateFailed(child, `it didn't answer initialize within ${secs(opts["init-timeout-ms"])}`),
      opts["init-timeout-ms"],
    ),
  );
  writeState();
}

function replayAnswered(child, msg) {
  if (child !== candidate || child.initialized) return;
  if (msg.error) return candidateFailed(child, `its initialize failed: ${msg.error.message ?? key(msg.error)}`);
  const version = msg.result?.protocolVersion;
  if (initResult && version !== initResult.protocolVersion) {
    return candidateFailed(
      child,
      `it speaks MCP ${version}, the client ${initResult.protocolVersion}: the client must reconnect to it`,
    );
  }
  child.initialized = true;
  child.serverInfo = msg.result?.serverInfo ?? null;
  if (initializedLine !== null) toChild(child, initializedLine);
  beginSwap(child);
}

/** The new child is ready: hold new requests, let the old child's calls finish, then swap. */
function beginSwap(next) {
  const old = current;
  if (!old) return swap(next, null);
  holding = true;
  if (old.inFlight.size === 0) return swap(next, old);
  log(
    `${describe(next)} is ready; waiting up to ${secs(opts["drain-ms"])} for ${old.inFlight.size} call(s) ` +
      `in flight on pid ${old.pid}`,
  );
  drainTimer = setTimeout(() => swap(next, old), opts["drain-ms"]);
  writeState();
}

function afterAnswer(child) {
  if (holding && child === current && child.inFlight.size === 0 && candidate?.initialized) swap(candidate, child);
}

function swap(next, old) {
  clearTimeout(drainTimer);
  drainTimer = null;
  if (old) {
    for (const req of old.inFlight.values()) {
      toClient(errorLine(req.id, unknownOutcome(req, "was restarted to load a new version")));
    }
    old.inFlight.clear();
    retiring.add(old);
    stopChild(old, `replaced by pid ${next.pid}`);
  }
  for (const t of next.timers) clearTimeout(t);
  next.timers = [];
  candidate = null;
  current = next;
  holding = false;
  attempt = 0;
  stats.done += 1;
  lastError = null;
  log(`now serving ${describe(next)}`);
  flushQueue();
  if (clientInit !== null) {
    const caps = initResult?.capabilities ?? {};
    toClient(JSON.stringify({ jsonrpc: "2.0", method: "notifications/tools/list_changed" }));
    if (caps.prompts) toClient(JSON.stringify({ jsonrpc: "2.0", method: "notifications/prompts/list_changed" }));
    if (caps.resources) toClient(JSON.stringify({ jsonrpc: "2.0", method: "notifications/resources/list_changed" }));
  }
  writeState();
  if (restartAgain) {
    restartAgain = false;
    setImmediate(() => beginRestart("asked for while the last one was under way"));
  }
}

function candidateFailed(child, reason) {
  if (child !== candidate) return;
  candidate = null;
  stopChild(child, "it failed to start", true);
  stats.failed += 1;
  lastError = reason;
  if (holding) {
    clearTimeout(drainTimer);
    drainTimer = null;
    holding = false;
  }
  if (current) {
    flushQueue();
    attempt += 1;
    if (attempt <= opts.retries) {
      const delay = Math.min(opts["backoff-ms"] * 2 ** (attempt - 1), opts["backoff-max-ms"]);
      log(`restart failed: ${reason}. ${describe(current)} keeps serving; trying again in ${secs(delay)}`);
      scheduleStart(delay);
    } else {
      log(`restart failed: ${reason}. ${describe(current)} keeps serving; no more tries until the next SIGHUP`);
      writeState();
    }
  } else {
    rejectQueue();
    const delay = backoff();
    log(`the server could not be started: ${reason}. Trying again in ${secs(delay)}`);
    scheduleStart(delay);
  }
}

// ---- the state file ---------------------------------------------------------------------------------------------

function writeState() {
  if (shuttingDown) return;
  let pending = null;
  if (holding && current) pending = `waiting for ${current.inFlight.size} call(s) in flight to finish`;
  else if (candidate) pending = "starting a new server";
  else if (retryTimer) pending = "waiting to try again";
  const state = {
    pid: process.pid,
    client: process.ppid,
    name: NAME,
    command,
    signal: "SIGHUP",
    started: iso(startedAt),
    updated: iso(Date.now()),
    server: current
      ? {
          pid: current.pid ?? null,
          since: iso(current.startedAt),
          name: current.serverInfo?.name ?? null,
          version: current.serverInfo?.version ?? null,
        }
      : null,
    restarts: { requested: stats.requested, done: stats.done, failed: stats.failed, pending, last_error: lastError },
  };
  try {
    fs.mkdirSync(stateDir, { recursive: true, mode: 0o700 });
    const tmp = `${statePath}.tmp`;
    fs.writeFileSync(tmp, `${JSON.stringify(state, null, 2)}\n`, { mode: 0o600 });
    fs.renameSync(tmp, statePath);
  } catch (e) {
    if (!stateWarned) log(`cannot write ${statePath} (${e.message}); SIGHUP still restarts the server`);
    stateWarned = true;
  }
}

function removeState() {
  try {
    fs.unlinkSync(statePath);
  } catch {
    // never written, or gone
  }
}

// ---- the end ----------------------------------------------------------------------------------------------------

function shutdown(why, now) {
  if (shuttingDown) {
    // A SIGTERM while stopping gently: signal the children at once.
    if (now) for (const c of [current, candidate, ...retiring]) if (c) stopChild(c, why, true);
    return;
  }
  shuttingDown = true;
  clearTimeout(retryTimer);
  clearTimeout(drainTimer);
  removeState();
  log(`${why}: stopping`);
  for (const c of [current, candidate, ...retiring]) if (c) stopChild(c, why, now);
  // However the children behave, the supervisor is gone a little after the last signal.
  setTimeout(finish, opts["grace-ms"] * 2 + 1_000).unref();
  maybeExit();
}

function maybeExit() {
  if ([current, candidate, ...retiring].every((c) => !c || c.exited)) finish();
}

function finish() {
  removeState();
  process.exitCode = exitCode;
  process.stdout.write("", () => process.exit(exitCode));
  setTimeout(() => process.exit(exitCode), 1_000).unref();
}

process.on("SIGHUP", () => requestRestart("SIGHUP"));
process.on("SIGTERM", () => shutdown("SIGTERM", true));
process.on("SIGINT", () => shutdown("SIGINT", true));
process.on("exit", removeState);
process.on("uncaughtException", (e) => log(`internal error, carrying on: ${e.stack ?? e}`));
process.stdout.on("error", (e) => shutdown(`the client's end closed (${e.code ?? e.message})`, true));

current = startChild();
writeState();
readLines(process.stdin, fromClient, () => shutdown("the client closed stdin", false));
