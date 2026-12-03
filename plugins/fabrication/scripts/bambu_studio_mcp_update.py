"""Is the bambu-studio MCP server older than the newest bambu-studio-mcp? And if so, restart it in place.

    python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py"            # report
    python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py" --prepare  # fetch the new version, restart

The plugin's launcher runs the server under a supervisor (mcp-supervisor.mjs), which holds Claude Code's
connection for the session while the server beneath it is replaced. --prepare has npx fetch the new version,
then sends the supervisor of each outdated server SIGHUP: it starts the new version beside the old one, swaps
them once the new one answers, and tells Claude Code to fetch the tool list again. No reconnect. It waits for
the supervisor's state file to say how it went, and reports the version now running.

It looks at the servers this Claude Code session started, and at every server under a supervisor, in any
session, since they all share npx's cache. It signals a supervisor only when ps shows it running and its state
file names the same pid. If the new version doesn't start, the old one keeps serving, and it says why; if a call
in flight holds the restart up past --wait, the restart finishes by itself. A server started without the
supervisor (by an older plugin, or with FABRICATION_MCP_SUPERVISOR=0), or whose supervisor can't be signalled,
can't be restarted from a session: only the person can, with /mcp, then plugin:fabrication:bambu-studio, then
Reconnect, and it says so. Stopping its process doesn't work (checked 2026-12-01: it only takes the bambu_*
tools away until the person reconnects), so this never stops a server.

A server from npx is outdated when it started before the newest version on npm was published, or when the
version npx installed for it is older. A server from a local build (the plugin's bambu_studio_mcp_dir option)
is outdated when the build changed after it started. Right after a release npm's CDN can answer "no matching
version" for a minute or so; --prepare retries.

Exit status: 0 current, or restarted onto the newest; 1 outdated, or a failure; 2 no server to look at.
Standard library only.
"""

import argparse
import datetime
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from typing import NoReturn

PACKAGE = "bambu-studio-mcp"
PS_LINE = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\w{3} \w{3}\s+\d+ \d\d:\d\d:\d\d \d{4})\s+(.*)$")
CLAUDE = re.compile(r"(^|/)claude(\s|$)")
NPX_SERVER = re.compile(r"\b(?:npm exec|npx)\b.*?\b(" + PACKAGE + r"@\S+)\s+serve\b")
LOCAL_SERVER = re.compile(r"^\S*node\s+(\S+)/dist/bin\.js\s+serve\b")
NPX_BIN = re.compile(r"(\S+/_npx/[0-9a-f]+)/node_modules/\.bin/" + PACKAGE + r"\b")
SUPERVISOR = re.compile(r"\bmcp-supervisor\.mjs\s.*--name\s+bambu-studio\b")
STATE_DIR = re.compile(r"\s--state-dir\s+(\S+)")
NAME = "bambu-studio"
RECONNECT = "to restart it, the person runs /mcp in Claude Code, picks plugin:fabrication:bambu-studio, then Reconnect"


def die(msg: str, code: int = 1) -> NoReturn:
    print("bambu_studio_mcp_update: " + msg, file=sys.stderr)
    sys.exit(code)


def processes():
    """{pid: {"ppid", "start" (epoch seconds), "command"}} for every process, from ps."""
    env = {**os.environ, "LC_ALL": "C"}
    out = subprocess.run(["ps", "-Ao", "pid=,ppid=,lstart=,command="], capture_output=True, text=True, check=True,
                         env=env).stdout
    procs = {}
    for line in out.splitlines():
        m = PS_LINE.match(line)
        if m:
            start = time.mktime(time.strptime(" ".join(m.group(3).split()), "%a %b %d %H:%M:%S %Y"))
            procs[int(m.group(1))] = {"ppid": int(m.group(2)), "start": start, "command": m.group(4)}
    return procs


def session(procs, pid):
    """The nearest ancestor of pid that is a Claude Code process, or None."""
    seen = set()
    while pid in procs and pid not in seen:
        seen.add(pid)
        if CLAUDE.search(procs[pid]["command"]):
            return pid
        pid = procs[pid]["ppid"]
    return None


def descendants(procs, pid):
    kids = [p for p, d in procs.items() if d["ppid"] == pid]
    out = list(kids)
    for k in kids:
        out += descendants(procs, k)
    return out


def servers(procs, claude):
    """The bambu-studio-mcp servers the Claude Code process started, and every one under a supervisor, as dicts.

    A supervised server is the supervisor's child, and its client is the supervisor's parent. The supervisor's own
    command line names the server's command too, so it is never taken for a server.
    """
    found = []
    for pid, d in sorted(procs.items()):
        if SUPERVISOR.search(d["command"]):
            continue
        parent = d["ppid"]
        supervisor = parent if parent in procs and SUPERVISOR.search(procs[parent]["command"]) else None
        if supervisor is None and (claude is None or parent != claude):
            continue
        m = NPX_SERVER.search(d["command"])
        if m:
            server = {"kind": "npx", "spec": m.group(1)}
        else:
            m = LOCAL_SERVER.match(d["command"])
            if not (m and package_name(m.group(1)) == PACKAGE):
                continue
            server = {"kind": "local", "dir": m.group(1)}
        server.update(pid=pid, start=d["start"], tree=descendants(procs, pid), supervisor=supervisor,
                      client=procs[supervisor]["ppid"] if supervisor else parent)
        found.append(server)
    return serving(procs, found)


def serving(procs, found):
    """One server per supervisor. During a restart it has two for a moment: the one its state file names as
    serving, else the newest."""
    by_supervisor = {}
    for s in found:
        if s["supervisor"] is not None:
            by_supervisor.setdefault(s["supervisor"], []).append(s)
    keep = set()
    for supervisor, children in by_supervisor.items():
        state = read_state(state_path(procs, supervisor), supervisor) or {}
        named = (state.get("server") or {}).get("pid")
        chosen = [s for s in children if s["pid"] == named] or [max(children, key=lambda s: (s["start"], s["pid"]))]
        keep.add(chosen[0]["pid"])
    return [s for s in found if s["supervisor"] is None or s["pid"] in keep]


def package_name(folder):
    try:
        with open(os.path.join(folder, "package.json"), encoding="utf-8") as f:
            return json.load(f).get("name")
    except (OSError, ValueError):
        return None


def installed_version(procs, server):
    """The version npx installed for this server, read from its npx folder (None if not found)."""
    for pid in server["tree"]:
        m = NPX_BIN.search(procs[pid]["command"])
        if m:
            path = os.path.join(m.group(1), "node_modules", PACKAGE, "package.json")
            try:
                with open(path, encoding="utf-8") as f:
                    return json.load(f).get("version")
            except (OSError, ValueError):
                return None
    return None


def newest():
    """(version, publish time as epoch seconds) of the package's latest dist-tag on npm."""
    try:
        out = subprocess.run(["npm", "view", PACKAGE, "dist-tags.latest", "time", "--json"], capture_output=True,
                             text=True, check=True, timeout=60).stdout
        d = json.loads(out)
        version = d["dist-tags.latest"]
        published = datetime.datetime.fromisoformat(d["time"][version].replace("Z", "+00:00")).timestamp()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as e:
        die("cannot read %s from npm (%s); offline?" % (PACKAGE, e))
    return version, published


def build_time(folder):
    """The newest modification time of the build and the JXA scripts in a local checkout."""
    latest = 0.0
    for sub in ("dist", "jxa"):
        for root, _, names in os.walk(os.path.join(folder, sub)):
            for n in names:
                if n.endswith(".js"):
                    latest = max(latest, os.path.getmtime(os.path.join(root, n)))
    return latest


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def judge(procs, server, latest=None):
    """(outdated, reason) for one server."""
    if server["kind"] == "local":
        built = build_time(server["dir"])
        if built > server["start"]:
            return True, "the build at %s changed at %s, after the server started" % (server["dir"], stamp(built))
        return False, "the build at %s hasn't changed since it started" % server["dir"]
    assert latest is not None, "npm's newest version is read for every npx server"
    version, published = latest
    have = installed_version(procs, server)
    if have is not None and have != version:
        return True, "it runs %s; npm's newest is %s" % (have, version)
    if server["start"] < published:
        return True, "it started before %s was published (%s)" % (version, stamp(published))
    return False, "it runs %s, npm's newest" % version


def warm(spec, version, tries=12, wait=15):
    """Have npx install the new version before the old server stops, so the next start finds it."""
    r = None
    for i in range(tries):
        r = subprocess.run(["npx", "-y", spec, "--version"], capture_output=True, text=True, check=False, timeout=180)
        if r.returncode == 0 and r.stdout.strip() == version:
            return
        if i + 1 < tries:
            time.sleep(wait)
    last = (r.stdout or r.stderr).strip()[-200:] if r is not None else "none"
    die("npx did not get %s %s in %d tries (last answer: %s)" % (PACKAGE, version, tries, last))


def state_path(procs, supervisor):
    """The supervisor's state file: in the folder its command line names, else where it would put it by default."""
    m = STATE_DIR.search(procs[supervisor]["command"])
    folder = m.group(1) if m else os.path.join(tempfile.gettempdir(), "fabrication-mcp-%d" % os.getuid())
    return os.path.join(folder, "%s-%d.json" % (NAME, supervisor))


def read_state(path, supervisor):
    """The state the supervisor wrote, or None unless it is there and names that supervisor."""
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return None
    if not (isinstance(state, dict) and state.get("pid") == supervisor and state.get("name") == NAME
            and isinstance(state.get("restarts"), dict)):
        return None
    return state


def restart(procs, server, wait):
    """Has the server's supervisor restart it, and waits for the outcome: (outcome, what happened).

    The outcome is "restarted"; "failed" (the new version didn't start, and the old one keeps serving: a reconnect
    would only start the failing version again); "pending" (it waits for a call in flight, and finishes by
    itself); or "unreachable" (the supervisor can't be asked: only a reconnect restarts the server).
    """
    supervisor = server["supervisor"]
    path = state_path(procs, supervisor)
    before = read_state(path, supervisor)
    if before is None:
        return "unreachable", "its supervisor (pid %d) has no state file at %s, so it isn't signalled" % (
            supervisor, path)
    try:
        os.kill(supervisor, signal.SIGHUP)
    except OSError as e:  # a sandboxed shell can't signal it; or it just ended
        return "unreachable", "could not signal its supervisor (pid %d): %s" % (supervisor, e.strerror or e)
    done, failed = before["restarts"].get("done", 0), before["restarts"].get("failed", 0)
    state = before
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        time.sleep(0.2)
        state = read_state(path, supervisor)
        if state is None:
            return "unreachable", "its supervisor (pid %d) stopped" % supervisor
        r = state["restarts"]
        if r.get("done", 0) > done:
            return "restarted", "now %s" % ((state.get("server") or {}).get("version") or "running")
        if r.get("failed", 0) > failed and not r.get("pending"):
            return "failed", ("the new version didn't start (%s); the old one keeps serving, so leave it, and run "
                              "this again later" % r.get("last_error"))
    pending = state["restarts"].get("pending") or "no answer yet"
    return "pending", ("not restarted within %d s (%s); the restart finishes by itself, so run this again in a "
                       "while" % (wait, pending))


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--prepare", action="store_true",
                    help="have npx fetch the new version, and restart supervised servers onto it")
    ap.add_argument("--wait", type=int, default=120, help="seconds to wait for each restart (default 120)")
    a = ap.parse_args(argv)

    procs = processes()
    claude = session(procs, os.getpid())
    found = servers(procs, claude)
    if not found:
        if claude is None:
            die("not run from a Claude Code session, and no server runs under the supervisor: run it through "
                "Claude Code's shell tool", 2)
        die("this Claude Code session (pid %d) runs no bambu-studio server: the person starts it with /mcp, "
            "plugin:fabrication:bambu-studio, Reconnect (or /reload-plugins)" % claude, 2)

    latest = newest() if any(s["kind"] == "npx" for s in found) else None
    outdated = []
    for s in found:
        old, why = judge(procs, s, latest)
        label = s["spec"] if s["kind"] == "npx" else "local build"
        where = ""
        if s["supervisor"] is not None:
            where += " under supervisor %d" % s["supervisor"]
        if s["client"] != claude:
            where += " (another session)"
        print("server %d (%s)%s, running since %s: %s, %s" % (s["pid"], label, where, stamp(s["start"]),
                                                            "OUTDATED" if old else "current", why))
        if old:
            outdated.append(s)
    if not outdated:
        return 0
    supervised = [s for s in outdated if s["supervisor"] is not None]
    by_hand = [s for s in outdated if s["supervisor"] is None]
    if not a.prepare:
        if supervised:
            fetch = "have npx fetch the new version and " if any(s["kind"] == "npx" for s in supervised) else ""
            print("run again with --prepare to %srestart the server in place; its tools stay connected" % fetch)
        elif any(s["kind"] == "npx" for s in by_hand):
            print("run again with --prepare to have npx fetch the new version first")
        if by_hand:
            print(RECONNECT)
        return 1

    if latest is not None:
        for spec in sorted({s["spec"] for s in outdated if s["kind"] == "npx"}):
            print("fetching %s %s through npx ..." % (PACKAGE, latest[0]))
            warm(spec, latest[0])
            print("npx has %s %s" % (PACKAGE, latest[0]))
    restarted, waiting = [], False
    for s in supervised:
        outcome, what = restart(procs, s, a.wait)
        print("server %d: %s" % (s["pid"], "restarted, " + what if outcome == "restarted" else what))
        if outcome == "restarted":
            restarted.append(what)
        elif outcome == "unreachable":
            by_hand.append(s)
        else:
            waiting = True
    if restarted:
        print("restarted %d server%s: %s" % (len(restarted), "" if len(restarted) == 1 else "s",
                                             ", ".join(sorted(set(restarted)))))
    if by_hand:
        print(RECONNECT)
    return 1 if by_hand or waiting else 0


if __name__ == "__main__":
    sys.exit(main())
